import json
import logging
import redis
from decimal import Decimal
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from celery import shared_task
from .models import Account, VirtualItem, TransactionEvent, EscrowQuarantine, SecurityAuditLog
from .risk_engine import FraudRiskEngine
from .security import CryptographicAuditLogger

logger = logging.getLogger(__name__)

# Initialize Redis client with fallback exception handling
try:
    redis_client = redis.Redis(
        host=settings.REDIS_HOST,
        port=settings.REDIS_PORT,
        db=0,
        decode_responses=True,
        socket_timeout=2
    )
except Exception as e:
    redis_client = None
    logger.warning(f"Redis client connection failed: {e}. Operating in synchronous fallback mode.")

STREAM_NAME = "stream:game_transactions"
CONSUMER_GROUP = "group:fraud_detectors"
CONSUMER_NAME = "worker_node_1"


def publish_transaction_event(event_data: dict) -> str:
    """
    Pushes transaction event payload to Redis Streams.
    Returns stream message ID or fallback notice.
    """
    if redis_client:
        try:
            # Create stream & consumer group if not existing
            try:
                redis_client.xgroup_create(STREAM_NAME, CONSUMER_GROUP, id='0', mkstream=True)
            except redis.exceptions.ResponseError:
                pass  # Group already exists

            msg_id = redis_client.xadd(STREAM_NAME, {'payload': json.dumps(event_data)})
            logger.info(f"Published event {event_data.get('transaction_id')} to Redis Stream {STREAM_NAME} (Msg ID: {msg_id})")
            return msg_id
        except Exception as err:
            logger.error(f"Failed to publish to Redis Stream: {err}")

    # Fallback to direct synchronous execution if Redis is unavailable
    process_transaction_event(event_data)
    return "SYNC_FALLBACK_SUCCESS"


@shared_task
def process_transaction_event_task(event_data: dict):
    """Celery task wrapper for asynchronous transaction risk evaluation & execution."""
    return process_transaction_event(event_data)


def process_transaction_event(event_data: dict) -> dict:
    """
    Core Worker Pipeline:
    1. Lock Account records with select_for_update() to prevent race conditions.
    2. Evaluate transaction with FraudRiskEngine heuristics & ML Isolation Forest.
    3. Enforce asset quarantine if risk >= 0.85 or perform atomic balance transfer.
    4. Commit cryptographic hash-chained SecurityAuditLog record.
    """
    tx_id = event_data.get('transaction_id')
    sender_id = event_data.get('sender_id')
    receiver_id = event_data.get('receiver_id')
    item_id = event_data.get('item_id')
    currency_amount = Decimal(str(event_data.get('currency_amount', 0.0)))
    unit_price = Decimal(str(event_data.get('unit_price', 0.0)))
    item_quantity = int(event_data.get('item_quantity', 1))

    with transaction.atomic():
        # Concurrency Safety: Lock sender and receiver accounts using select_for_update()
        sender = Account.objects.select_for_update().get(id=sender_id)
        receiver = Account.objects.select_for_update().get(id=receiver_id)
        item = VirtualItem.objects.get(id=item_id) if item_id else None

        # Fetch or create pending TransactionEvent
        tx_event, created = TransactionEvent.objects.get_or_create(
            id=tx_id,
            defaults={
                'sender': sender,
                'receiver': receiver,
                'item': item,
                'item_quantity': item_quantity,
                'currency_amount': currency_amount,
                'unit_price': unit_price,
                'transaction_type': event_data.get('transaction_type', TransactionEvent.TYPE_DIRECT_TRADE),
                'hmac_signature': event_data.get('hmac_signature', ''),
                'status': TransactionEvent.STATUS_PENDING
            }
        )

        # Execute Fraud Risk Engine Evaluation
        engine = FraudRiskEngine()
        evaluation = engine.evaluate_transaction(
            sender=sender,
            receiver=receiver,
            currency_amount=float(currency_amount),
            item=item,
            unit_price=float(unit_price)
        )

        risk_score = evaluation['risk_score']
        should_quarantine = evaluation['should_quarantine']
        reasons = evaluation['reasons']
        metrics = evaluation['metrics']

        tx_event.risk_score = risk_score

        if should_quarantine:
            # Execute Automated Asset Quarantine
            tx_event.status = TransactionEvent.STATUS_QUARANTINED
            tx_event.save()

            # Update sender & receiver risk state without terminating gameplay session
            sender.risk_status = Account.RISK_QUARANTINED if risk_score >= 0.90 else Account.RISK_SUSPICIOUS
            sender.risk_score = max(sender.risk_score, risk_score)
            sender.is_flagged = True
            sender.save()

            receiver.risk_score = max(receiver.risk_score, risk_score * 0.8)
            if receiver.risk_score >= 0.85:
                receiver.risk_status = Account.RISK_SUSPICIOUS
                receiver.is_flagged = True
            receiver.save()

            # Divert pending assets into EscrowQuarantine table
            quarantine = EscrowQuarantine.objects.create(
                transaction=tx_event,
                sender=sender,
                receiver=receiver,
                quarantined_currency=currency_amount,
                quarantined_item=item,
                item_quantity=item_quantity,
                reason="; ".join(reasons) if reasons else "High risk composite fraud score",
                risk_score=risk_score,
                z_score_velocity=metrics['z_score_1h'],
                price_deviation_ratio=metrics['price_deviation_ratio'],
                graph_centrality=metrics['receiver_centrality'],
                ml_anomaly_score=metrics['ml_anomaly_score'],
                status=EscrowQuarantine.STATUS_HELD
            )

            # Cryptographic Audit Log
            CryptographicAuditLogger.log_event(
                event_type='AUTOMATED_QUARANTINE_TRIGGER',
                actor_id='RISK_ENGINE_WORKER',
                target_id=str(tx_event.id),
                action_payload={
                    'transaction_id': str(tx_event.id),
                    'quarantine_id': str(quarantine.id),
                    'sender': sender.username,
                    'receiver': receiver.username,
                    'risk_score': risk_score,
                    'reasons': reasons,
                    'metrics': metrics
                }
            )

            logger.warning(f"QUARANTINE TRIGGERED for Tx {tx_event.id}: Score {risk_score:.2f} ({sender.username} -> {receiver.username})")
            return {
                'status': 'QUARANTINED',
                'transaction_id': str(tx_event.id),
                'risk_score': risk_score,
                'quarantine_id': str(quarantine.id)
            }

        else:
            # Verify Sender Balance before completing transaction
            if currency_amount > 0 and sender.gold_balance < currency_amount:
                tx_event.status = TransactionEvent.STATUS_REJECTED
                tx_event.save()
                return {'status': 'REJECTED', 'reason': 'Insufficient gold balance'}

            # Perform Atomic Balance Transfer
            if currency_amount > 0:
                sender.gold_balance -= currency_amount
                receiver.gold_balance += currency_amount
                sender.save()
                receiver.save()

            tx_event.status = TransactionEvent.STATUS_COMPLETED
            tx_event.save()

            # Cryptographic Audit Log for Completed Transaction
            CryptographicAuditLogger.log_event(
                event_type='TRANSACTION_COMPLETED',
                actor_id='RISK_ENGINE_WORKER',
                target_id=str(tx_event.id),
                action_payload={
                    'transaction_id': str(tx_event.id),
                    'sender': sender.username,
                    'receiver': receiver.username,
                    'currency_amount': float(currency_amount),
                    'risk_score': risk_score
                }
            )

            return {
                'status': 'COMPLETED',
                'transaction_id': str(tx_event.id),
                'risk_score': risk_score
            }


@shared_task
def consume_redis_stream_batch():
    """
    Celery task to poll Redis Stream consumer group with XREADGROUP and XACK acknowledgment.
    Moves unprocessable/malformed packets to Dead-Letter Queue (DLQ).
    """
    if not redis_client:
        return 0

    processed_count = 0
    try:
        entries = redis_client.xreadgroup(
            groupname=CONSUMER_GROUP,
            consumername=CONSUMER_NAME,
            streams={STREAM_NAME: '>'},
            count=20,
            block=100
        )

        for stream_name, message_list in entries:
            for message_id, message_data in message_list:
                try:
                    payload = json.loads(message_data.get('payload', '{}'))
                    process_transaction_event(payload)
                    # Acknowledge processed message
                    redis_client.xack(STREAM_NAME, CONSUMER_GROUP, message_id)
                    processed_count += 1
                except Exception as ex:
                    logger.error(f"DLQ ROUTE: Error processing Redis stream message {message_id}: {ex}")
                    # Push to Dead-Letter Stream
                    redis_client.xadd("stream:game_transactions_dlq", {
                        'failed_msg_id': message_id,
                        'error': str(ex),
                        'raw_data': str(message_data)
                    })
                    redis_client.xack(STREAM_NAME, CONSUMER_GROUP, message_id)

    except Exception as e:
        logger.error(f"Redis Stream Consumer polling exception: {e}")

    return processed_count
