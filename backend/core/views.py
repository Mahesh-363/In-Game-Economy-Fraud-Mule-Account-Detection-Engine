import uuid
import random
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from rest_framework import viewsets, status, views
from rest_framework.response import Response
from rest_framework.decorators import action
from .models import Account, VirtualItem, MarketListing, TransactionEvent, EscrowQuarantine, SecurityAuditLog
from .serializers import (
    AccountSerializer, VirtualItemSerializer, MarketListingSerializer,
    TransactionEventSerializer, EscrowQuarantineSerializer, SecurityAuditLogSerializer,
    TransactionIngestSerializer
)
from .security import IsValidHMACSignedRequest, CryptographicAuditLogger, generate_hmac_signature
from .tasks import publish_transaction_event, process_transaction_event
from .risk_engine import FraudRiskEngine


class TransactionIngestView(views.APIView):
    """
    High-Throughput DRF Transaction Ingestion Endpoint.
    Validates HMAC signatures and publishes payloads to Redis Streams.
    """
    permission_classes = [IsValidHMACSignedRequest]

    def post(self, request, *args, **kwargs):
        serializer = TransactionIngestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        tx_id = str(uuid.uuid4())
        
        event_payload = {
            'transaction_id': tx_id,
            'sender_id': str(data['sender_id']),
            'receiver_id': str(data['receiver_id']),
            'transaction_type': data.get('transaction_type', TransactionEvent.TYPE_DIRECT_TRADE),
            'currency_amount': float(data['currency_amount']),
            'item_id': str(data['item_id']) if data.get('item_id') else None,
            'item_quantity': data.get('item_quantity', 1),
            'unit_price': float(data.get('unit_price', 0.0)),
            'hmac_signature': request.headers.get('X-Signature', 'SIMULATED_SIG'),
            'timestamp': timezone.now().isoformat()
        }

        # Push to Redis Streams / Worker Pipeline
        stream_res = publish_transaction_event(event_payload)

        # Retrieve resulting transaction record if available
        tx_obj = TransactionEvent.objects.filter(id=tx_id).first()
        status_str = tx_obj.status if tx_obj else "PENDING_STREAM"
        risk_score = tx_obj.risk_score if tx_obj else 0.0

        return Response({
            'status': 'ACCEPTED',
            'transaction_id': tx_id,
            'stream_result': stream_res,
            'execution_status': status_str,
            'risk_score': risk_score
        }, status=status.HTTP_202_ACCEPTED)


class DashboardMetricsView(views.APIView):
    """
    Returns real-time metrics summary for Moderator Fraud Ops Dashboard.
    """
    def get(self, request, *args, **kwargs):
        now = timezone.now()
        h24_ago = now - timedelta(hours=24)

        tx_24h = TransactionEvent.objects.filter(created_at__gte=h24_ago)
        total_tx_count = tx_24h.count()
        total_tx_volume = sum([float(tx.currency_amount) for tx in tx_24h]) if total_tx_count else 0.0
        
        flagged_tx_count = tx_24h.filter(risk_score__gte=0.85).count()
        flagged_rate = (flagged_tx_count / total_tx_count * 100.0) if total_tx_count else 0.0

        active_quarantines = EscrowQuarantine.objects.filter(status=EscrowQuarantine.STATUS_HELD)
        quarantined_count = active_quarantines.count()
        quarantined_gold = sum([float(q.quarantined_currency) for q in active_quarantines]) if quarantined_count else 0.0

        all_accounts = Account.objects.all()
        quarantined_accounts_count = all_accounts.filter(risk_status=Account.RISK_QUARANTINED).count()
        suspicious_accounts_count = all_accounts.filter(risk_status=Account.RISK_SUSPICIOUS).count()

        avg_risk_score = Account.objects.all().values_list('risk_score', flat=True)
        avg_risk = float(sum(avg_risk_score) / len(avg_risk_score)) if avg_risk_score else 0.0

        # Run hash-chain verification check
        chain_verification = CryptographicAuditLogger.verify_chain_integrity()

        return Response({
            'total_24h_volume': round(total_tx_volume, 2),
            'total_24h_transactions': total_tx_count,
            'flagged_transactions_count': flagged_tx_count,
            'flagged_rate_percent': round(flagged_rate, 2),
            'active_quarantines_count': quarantined_count,
            'quarantined_gold_value': round(quarantined_gold, 2),
            'quarantined_accounts_count': quarantined_accounts_count,
            'suspicious_accounts_count': suspicious_accounts_count,
            'average_account_risk': round(avg_risk, 3),
            'audit_chain_status': chain_verification['status'],
            'audit_chain_records': chain_verification.get('total_records', 0),
            'latest_hash': chain_verification.get('latest_hash', '0'*64)[:16] + '...'
        })


class MuleNetworkGraphView(views.APIView):
    """
    Constructs and exports directed NetworkX graph data for frontend Mule Network Cluster visualization.
    """
    def get(self, request, *args, **kwargs):
        engine = FraudRiskEngine()
        accounts = Account.objects.all()
        txs = TransactionEvent.objects.all().order_by('-created_at')[:200]

        nodes = []
        for acc in accounts:
            # calculate graph metrics for node
            nodes.append({
                'id': str(acc.id),
                'username': acc.username,
                'role': acc.account_role,
                'risk_status': acc.risk_status,
                'risk_score': round(acc.risk_score, 3),
                'gold_balance': float(acc.gold_balance),
                'is_flagged': acc.is_flagged
            })

        edges = []
        edge_map = {}
        for tx in txs:
            s_id, r_id = str(tx.sender_id), str(tx.receiver_id)
            key = f"{s_id}->{r_id}"
            if key not in edge_map:
                edge_map[key] = {
                    'id': str(tx.id),
                    'source': s_id,
                    'target': r_id,
                    'amount': float(tx.currency_amount),
                    'tx_count': 1,
                    'max_risk_score': round(tx.risk_score, 3),
                    'status': tx.status
                }
            else:
                edge_map[key]['amount'] += float(tx.currency_amount)
                edge_map[key]['tx_count'] += 1
                edge_map[key]['max_risk_score'] = max(edge_map[key]['max_risk_score'], round(tx.risk_score, 3))

        edges = list(edge_map.values())

        return Response({
            'nodes': nodes,
            'edges': edges,
            'timestamp': timezone.now().isoformat()
        })


class CaseTriageViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Moderator Case Triage & Escrow Management.
    """
    queryset = EscrowQuarantine.objects.all().order_by('-created_at')
    serializer_class = EscrowQuarantineSerializer

    @action(detail=True, methods=['post'], url_path='triage')
    def triage_case(self, request, pk=None):
        """
        Moderator Triage Endpoint:
        Action: APPROVE_RELEASE (releases escrowed gold, sets status to APPROVED_RELEASED, updates account status)
        Action: CONFIRM_BAN_SLASH (slashes escrowed gold, sets account to QUARANTINED, marks as CONFIRMED_SLASHED)
        """
        quarantine = self.get_object()
        action_type = request.data.get('action') # 'APPROVE_RELEASE' or 'CONFIRM_BAN_SLASH'
        notes = request.data.get('notes', 'Moderator action taken.')
        actor = request.data.get('moderator_username', 'MODERATOR_ADMIN')

        if quarantine.status != EscrowQuarantine.STATUS_HELD:
            return Response({'error': f"Case is already resolved ({quarantine.status})."}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            tx = quarantine.transaction
            sender = Account.objects.select_for_update().get(id=quarantine.sender_id)
            receiver = Account.objects.select_for_update().get(id=quarantine.receiver_id)

            if action_type == 'APPROVE_RELEASE':
                # Release quarantined funds to receiver
                quarantine.status = EscrowQuarantine.STATUS_APPROVED_RELEASED
                quarantine.resolved_at = timezone.now()
                quarantine.save()

                tx.status = TransactionEvent.STATUS_COMPLETED
                tx.save()

                if quarantine.quarantined_currency > 0:
                    receiver.gold_balance += quarantine.quarantined_currency
                    receiver.save()

                sender.risk_status = Account.RISK_CLEAN
                sender.is_flagged = False
                sender.save()

                CryptographicAuditLogger.log_event(
                    event_type='MODERATOR_CASE_APPROVED_RELEASED',
                    actor_id=actor,
                    target_id=str(quarantine.id),
                    action_payload={
                        'quarantine_id': str(quarantine.id),
                        'transaction_id': str(tx.id),
                        'action': 'APPROVE_RELEASE',
                        'released_amount': float(quarantine.quarantined_currency),
                        'notes': notes
                    }
                )

                return Response({'message': 'Escrow released successfully.', 'status': quarantine.status})

            elif action_type == 'CONFIRM_BAN_SLASH':
                # Slash assets permanently and quarantine account
                quarantine.status = EscrowQuarantine.STATUS_CONFIRMED_SLASHED
                quarantine.resolved_at = timezone.now()
                quarantine.save()

                tx.status = TransactionEvent.STATUS_REJECTED
                tx.save()

                sender.risk_status = Account.RISK_QUARANTINED
                sender.is_flagged = True
                sender.save()

                receiver.risk_status = Account.RISK_SUSPICIOUS
                receiver.is_flagged = True
                receiver.save()

                CryptographicAuditLogger.log_event(
                    event_type='MODERATOR_CASE_CONFIRMED_SLASHED',
                    actor_id=actor,
                    target_id=str(quarantine.id),
                    action_payload={
                        'quarantine_id': str(quarantine.id),
                        'transaction_id': str(tx.id),
                        'action': 'CONFIRM_BAN_SLASH',
                        'slashed_amount': float(quarantine.quarantined_currency),
                        'banned_account': sender.username,
                        'notes': notes
                    }
                )

                return Response({'message': 'Assets slashed & account quarantined permanently.', 'status': quarantine.status})

            else:
                return Response({'error': 'Invalid action type. Expected APPROVE_RELEASE or CONFIRM_BAN_SLASH.'}, status=status.HTTP_400_BAD_REQUEST)


class SecurityAuditLogViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Read-only endpoint for Zero-Trust Append-Only Security Audit Logs.
    """
    queryset = SecurityAuditLog.objects.all().order_by('-timestamp')
    serializer_class = SecurityAuditLogSerializer

    @action(detail=False, methods=['get'], url_path='verify-chain')
    def verify_chain(self, request):
        result = CryptographicAuditLogger.verify_chain_integrity()
        return Response(result)


class FraudSimulationView(views.APIView):
    """
    Triggers simulated real-money trading (RMT) and bot farm network attacks
    to demonstrate live anomaly detection, NetworkX graph analysis, and automated escrow quarantine.
    """
    def post(self, request, *args, **kwargs):
        scenario = request.data.get('scenario', 'BOT_MULE_RMT_ATTACK')

        with transaction.atomic():
            # Create synthetic accounts for simulation if they don't exist
            item, _ = VirtualItem.objects.get_or_create(
                name='Demon Blade of Chaos',
                defaults={'rarity': VirtualItem.RARITY_LEGENDARY, 'base_value': Decimal('15000.00')}
            )

            # Legitimate player base
            alice, _ = Account.objects.get_or_create(username='LegitAlice', defaults={'email': 'alice@game.io', 'gold_balance': Decimal('25000.00'), 'account_role': Account.ROLE_PLAYER})
            bob, _ = Account.objects.get_or_create(username='LegitBob', defaults={'email': 'bob@game.io', 'gold_balance': Decimal('18000.00'), 'account_role': Account.ROLE_PLAYER})

            # Bot farm cluster (5 accounts)
            bot_farm = []
            for i in range(1, 6):
                bot, _ = Account.objects.get_or_create(
                    username=f'FarmBot_00{i}',
                    defaults={'email': f'bot_{i}@goldfarm.xyz', 'gold_balance': Decimal('50000.00'), 'account_role': Account.ROLE_BOT_FARM}
                )
                bot_farm.append(bot)

            # Wealth Mule Accounts (2 accounts)
            mule1, _ = Account.objects.get_or_create(username='WealthMule_Alpha', defaults={'email': 'mule1@rmt.com', 'gold_balance': Decimal('500.00'), 'account_role': Account.ROLE_MULE})
            mule2, _ = Account.objects.get_or_create(username='WealthMule_Beta', defaults={'email': 'mule2@rmt.com', 'gold_balance': Decimal('1200.00'), 'account_role': Account.ROLE_MULE})

            # Central RMT Hub Account
            rmt_hub, _ = Account.objects.get_or_create(username='RMT_CentralHub_99', defaults={'email': 'hub@blackmarket.net', 'gold_balance': Decimal('10000.00'), 'account_role': Account.ROLE_RMT_HUB})

            results = []

            # 1. Normal trade baseline (low risk)
            tx1 = {
                'transaction_id': str(uuid.uuid4()),
                'sender_id': str(alice.id),
                'receiver_id': str(bob.id),
                'currency_amount': 250.0,
                'unit_price': 250.0,
                'item_id': str(item.id),
                'transaction_type': TransactionEvent.TYPE_DIRECT_TRADE,
                'hmac_signature': generate_hmac_signature({'tx': 'legit'})
            }
            results.append(process_transaction_event(tx1))

            # 2. Bot Farm -> Mule 1 rapid transfers (star topology)
            for bot in bot_farm:
                tx_bot = {
                    'transaction_id': str(uuid.uuid4()),
                    'sender_id': str(bot.id),
                    'receiver_id': str(mule1.id),
                    'currency_amount': 12500.0,
                    'unit_price': 10.0, # abnormal price deviation
                    'item_id': str(item.id),
                    'transaction_type': TransactionEvent.TYPE_GOLD_TRANSFER,
                    'hmac_signature': generate_hmac_signature({'bot': bot.username})
                }
                results.append(process_transaction_event(tx_bot))

            # 3. Mule 1 & Mule 2 -> Central RMT Hub huge transfer
            tx_mule = {
                'transaction_id': str(uuid.uuid4()),
                'sender_id': str(mule1.id),
                'receiver_id': str(rmt_hub.id),
                'currency_amount': 85000.0,
                'unit_price': 5.0,
                'item_id': str(item.id),
                'transaction_type': TransactionEvent.TYPE_GOLD_TRANSFER,
                'hmac_signature': generate_hmac_signature({'mule': mule1.username})
            }
            results.append(process_transaction_event(tx_mule))

        return Response({
            'message': 'Fraud network attack simulation executed successfully.',
            'total_simulated_transactions': len(results),
            'quarantines_triggered': len([r for r in results if r.get('status') == 'QUARANTINED']),
            'results': results
        })
