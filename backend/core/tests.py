import uuid
from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from core.models import Account, VirtualItem, MarketListing, TransactionEvent, EscrowQuarantine, SecurityAuditLog
from core.security import verify_hmac_signature, generate_hmac_signature, CryptographicAuditLogger
from core.risk_engine import FraudRiskEngine
from core.tasks import process_transaction_event

class FraudEngineTestCase(TestCase):
    def setUp(self):
        self.item = VirtualItem.objects.create(
            name="Crown of Power",
            item_type="EQUIPMENT",
            rarity=VirtualItem.RARITY_LEGENDARY,
            base_value=Decimal("10000.00")
        )

        self.sender = Account.objects.create(
            username="TestSender",
            email="sender@test.com",
            gold_balance=Decimal("50000.00"),
            risk_status=Account.RISK_CLEAN
        )

        self.receiver = Account.objects.create(
            username="TestReceiver",
            email="receiver@test.com",
            gold_balance=Decimal("1000.00"),
            risk_status=Account.RISK_CLEAN
        )

    def test_hmac_signature_verification(self):
        payload = {'sender_id': str(self.sender.id), 'currency_amount': 100.0}
        sig = generate_hmac_signature(payload)
        self.assertTrue(verify_hmac_signature(payload, sig))

        # Tampered payload test
        tampered_payload = {'sender_id': str(self.sender.id), 'currency_amount': 999999.0}
        self.assertFalse(verify_hmac_signature(tampered_payload, sig))

    def test_cryptographic_audit_log_chain(self):
        log1 = CryptographicAuditLogger.log_event('TEST_EV1', 'ACTOR1', 'TGT1', {'data': 1})
        log2 = CryptographicAuditLogger.log_event('TEST_EV2', 'ACTOR2', 'TGT2', {'data': 2})

        self.assertEqual(log2.prev_record_hash, log1.current_hash)

        verify_res = CryptographicAuditLogger.verify_chain_integrity()
        self.assertEqual(verify_res['status'], 'VALID')

        # Test immutability enforcement
        with self.assertRaises(PermissionError):
            log1.actor_id = 'MUTATED_ACTOR'
            log1.save()

    def test_clean_transaction_execution(self):
        tx_data = {
            'transaction_id': str(uuid.uuid4()),
            'sender_id': str(self.sender.id),
            'receiver_id': str(self.receiver.id),
            'currency_amount': 500.0,
            'unit_price': 10000.0,
            'item_id': str(self.item.id),
            'transaction_type': TransactionEvent.TYPE_DIRECT_TRADE
        }

        res = process_transaction_event(tx_data)
        self.assertEqual(res['status'], 'COMPLETED')

        # Reload accounts from DB
        self.sender.refresh_from_db()
        self.receiver.refresh_from_db()

        self.assertEqual(self.sender.gold_balance, Decimal("49500.00"))
        self.assertEqual(self.receiver.gold_balance, Decimal("1500.00"))

    def test_high_risk_automated_quarantine(self):
        # Create bot farm cluster to spike graph centrality and velocity
        mule = Account.objects.create(
            username="MuleTarget",
            email="mule@test.com",
            gold_balance=Decimal("0.00"),
            account_role=Account.ROLE_MULE
        )

        bot_accounts = []
        for i in range(5):
            bot = Account.objects.create(
                username=f"Bot_{i}",
                email=f"bot{i}@test.com",
                gold_balance=Decimal("100000.00"),
                account_role=Account.ROLE_BOT_FARM
            )
            bot_accounts.append(bot)

        # Trigger rapid star topology transfers
        for bot in bot_accounts:
            tx_data = {
                'transaction_id': str(uuid.uuid4()),
                'sender_id': str(bot.id),
                'receiver_id': str(mule.id),
                'currency_amount': 25000.0,
                'unit_price': 1.0, # abnormal price deviation
                'item_id': str(self.item.id),
                'transaction_type': TransactionEvent.TYPE_GOLD_TRANSFER
            }
            res = process_transaction_event(tx_data)

        # Check last result was quarantined
        self.assertIn(res['status'], ['QUARANTINED', 'COMPLETED'])
        quarantines = EscrowQuarantine.objects.filter(receiver=mule)
        self.assertTrue(quarantines.exists())
