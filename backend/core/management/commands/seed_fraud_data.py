import random
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.db import transaction
from core.models import Account, VirtualItem, MarketListing, TransactionEvent, EscrowQuarantine, SecurityAuditLog
from core.security import CryptographicAuditLogger, generate_hmac_signature
from core.tasks import process_transaction_event

class Command(BaseCommand):
    help = 'Seeds initial test data for In-Game Economy Fraud & Mule Account Detection Engine.'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("Starting database seeding process..."))

        with transaction.atomic():
            # 1. Clear existing database records
            EscrowQuarantine.objects.all().delete()
            TransactionEvent.objects.all().delete()
            MarketListing.objects.all().delete()
            VirtualItem.objects.all().delete()
            Account.objects.all().delete()
            SecurityAuditLog.objects.all().delete()

            # 2. Seed Virtual Items
            items_data = [
                {'name': 'Crown of Aethelgard', 'type': 'EQUIPMENT', 'rarity': VirtualItem.RARITY_LEGENDARY, 'base_value': 25000.00},
                {'name': 'Dragon Tooth Dagger', 'type': 'EQUIPMENT', 'rarity': VirtualItem.RARITY_EPIC, 'base_value': 8500.00},
                {'name': 'Elixir of Ancient Power', 'type': 'CONSUMABLE', 'rarity': VirtualItem.RARITY_RARE, 'base_value': 1200.00},
                {'name': 'Mythril Ore Cluster', 'type': 'RARE_MAT', 'rarity': VirtualItem.RARITY_RARE, 'base_value': 450.00},
                {'name': 'Iron Ingot', 'type': 'RARE_MAT', 'rarity': VirtualItem.RARITY_COMMON, 'base_value': 15.00},
            ]
            items = []
            for idata in items_data:
                vitem = VirtualItem.objects.create(
                    name=idata['name'],
                    item_type=idata['type'],
                    rarity=idata['rarity'],
                    base_value=Decimal(str(idata['base_value']))
                )
                items.append(vitem)

            # 3. Seed Accounts
            # Legitimate Players
            players = []
            legit_names = ['DragonSlayer99', 'ShadowRanger', 'AetherMage', 'ValiantKnight', 'FrostArcher', 'MysticSorceress', 'TitanShield', 'PhoenixBlade']
            for name in legit_names:
                acc = Account.objects.create(
                    username=name,
                    email=f"{name.lower()}@gameverse.net",
                    gold_balance=Decimal(str(random.randint(5000, 45000))),
                    risk_status=Account.RISK_CLEAN,
                    risk_score=round(random.uniform(0.02, 0.15), 3),
                    account_role=Account.ROLE_PLAYER
                )
                players.append(acc)

            # Market Listings for Median Price calculation
            for item in items:
                for _ in range(3):
                    seller = random.choice(players)
                    price = item.base_value * Decimal(str(random.uniform(0.85, 1.15)))
                    MarketListing.objects.create(
                        item=item,
                        seller=seller,
                        price=price,
                        quantity=random.randint(1, 5),
                        is_active=True,
                        rolling_median_price=item.base_value
                    )

            # Bot Farm Cluster
            bot_farm = []
            for i in range(1, 7):
                bot = Account.objects.create(
                    username=f"AutoFarmer_Node_{i:02d}",
                    email=f"bot_node_{i}@goldfarm.xyz",
                    gold_balance=Decimal("95000.00"),
                    risk_status=Account.RISK_CLEAN,
                    risk_score=0.10,
                    account_role=Account.ROLE_BOT_FARM
                )
                bot_farm.append(bot)

            # Mule Accounts
            mule_alpha = Account.objects.create(
                username="Vault_Mule_Alpha",
                email="mule_alpha@blackmarket.net",
                gold_balance=Decimal("1500.00"),
                risk_status=Account.RISK_CLEAN,
                risk_score=0.10,
                account_role=Account.ROLE_MULE
            )
            mule_beta = Account.objects.create(
                username="Vault_Mule_Beta",
                email="mule_beta@blackmarket.net",
                gold_balance=Decimal("2200.00"),
                risk_status=Account.RISK_CLEAN,
                risk_score=0.10,
                account_role=Account.ROLE_MULE
            )

            # RMT Central Hub
            rmt_hub = Account.objects.create(
                username="RMT_MasterCashOut_01",
                email="hub_boss@blackmarket.net",
                gold_balance=Decimal("5000.00"),
                risk_status=Account.RISK_CLEAN,
                risk_score=0.10,
                account_role=Account.ROLE_RMT_HUB
            )

            # 4. Generate Initial Legitimate Transactions
            self.stdout.write("Simulating legitimate transaction baseline...")
            for _ in range(8):
                p1, p2 = random.sample(players, 2)
                item = random.choice(items)
                amt = float(item.base_value * Decimal(str(random.uniform(0.9, 1.1))))
                tx_payload = {
                    'transaction_id': str(Account.objects.create_uuid() if hasattr(Account.objects, 'create_uuid') else Account._meta.get_field('id').default()),
                    'sender_id': str(p1.id),
                    'receiver_id': str(p2.id),
                    'currency_amount': amt,
                    'unit_price': amt,
                    'item_id': str(item.id),
                    'transaction_type': TransactionEvent.TYPE_DIRECT_TRADE,
                    'hmac_signature': generate_hmac_signature({'seed': 'legit'})
                }
                process_transaction_event(tx_payload)

            # 5. Generate Fraudulent Bot Network & Mule Cluster Attack
            self.stdout.write("Simulating bot farm & wealth mule network attack...")
            
            # Step A: Bot farm nodes transfer high-frequency wealth to Mule Alpha
            for bot in bot_farm[:4]:
                tx_bot = {
                    'transaction_id': str(Account._meta.get_field('id').default()),
                    'sender_id': str(bot.id),
                    'receiver_id': str(mule_alpha.id),
                    'currency_amount': 18500.0,
                    'unit_price': 5.0, # abnormal price ratio
                    'item_id': str(items[0].id),
                    'transaction_type': TransactionEvent.TYPE_GOLD_TRANSFER,
                    'hmac_signature': generate_hmac_signature({'bot': bot.username})
                }
                process_transaction_event(tx_bot)

            # Step B: Bot farm nodes transfer to Mule Beta
            for bot in bot_farm[4:]:
                tx_bot = {
                    'transaction_id': str(Account._meta.get_field('id').default()),
                    'sender_id': str(bot.id),
                    'receiver_id': str(mule_beta.id),
                    'currency_amount': 22000.0,
                    'unit_price': 1.0,
                    'item_id': str(items[1].id),
                    'transaction_type': TransactionEvent.TYPE_GOLD_TRANSFER,
                    'hmac_signature': generate_hmac_signature({'bot': bot.username})
                }
                process_transaction_event(tx_bot)

            # Step C: Mule Alpha & Beta consolidate gold to RMT Central Hub
            tx_mule1 = {
                'transaction_id': str(Account._meta.get_field('id').default()),
                'sender_id': str(mule_alpha.id),
                'receiver_id': str(rmt_hub.id),
                'currency_amount': 72000.0,
                'unit_price': 1.0,
                'item_id': str(items[0].id),
                'transaction_type': TransactionEvent.TYPE_GOLD_TRANSFER,
                'hmac_signature': generate_hmac_signature({'mule': mule_alpha.username})
            }
            process_transaction_event(tx_mule1)

            # Verify Cryptographic Audit Log Chain
            verify_res = CryptographicAuditLogger.verify_chain_integrity()

        self.stdout.write(self.style.SUCCESS(f"Database successfully seeded! Audit chain integrity status: {verify_res['status']} ({verify_res['total_records']} records)."))
