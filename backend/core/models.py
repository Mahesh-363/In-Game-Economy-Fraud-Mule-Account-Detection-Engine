import uuid
import json
import hashlib
from django.db import models, transaction
from django.utils import timezone

class Account(models.Model):
    RISK_CLEAN = 'CLEAN'
    RISK_SUSPICIOUS = 'SUSPICIOUS'
    RISK_QUARANTINED = 'QUARANTINED'

    RISK_STATUS_CHOICES = [
        (RISK_CLEAN, 'Clean'),
        (RISK_SUSPICIOUS, 'Suspicious'),
        (RISK_QUARANTINED, 'Quarantined'),
    ]

    ROLE_PLAYER = 'PLAYER'
    ROLE_BOT_FARM = 'BOT_FARM'
    ROLE_MULE = 'MULE'
    ROLE_RMT_HUB = 'RMT_HUB'

    ROLE_CHOICES = [
        (ROLE_PLAYER, 'Regular Player'),
        (ROLE_BOT_FARM, 'Bot Farm Account'),
        (ROLE_MULE, 'Wealth Mule Account'),
        (ROLE_RMT_HUB, 'RMT Central Hub'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(max_length=64, unique=True)
    email = models.EmailField(unique=True)
    gold_balance = models.DecimalField(max_digits=18, decimal_places=2, default=0.00)
    risk_status = models.CharField(max_length=20, choices=RISK_STATUS_CHOICES, default=RISK_CLEAN)
    risk_score = models.FloatField(default=0.0)
    is_flagged = models.BooleanField(default=False)
    account_role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_PLAYER)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.username} ({self.risk_status})"


class VirtualItem(models.Model):
    RARITY_COMMON = 'COMMON'
    RARITY_RARE = 'RARE'
    RARITY_EPIC = 'EPIC'
    RARITY_LEGENDARY = 'LEGENDARY'

    RARITY_CHOICES = [
        (RARITY_COMMON, 'Common'),
        (RARITY_RARE, 'Rare'),
        (RARITY_EPIC, 'Epic'),
        (RARITY_LEGENDARY, 'Legendary'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=128)
    item_type = models.CharField(max_length=64, default='EQUIPMENT')
    rarity = models.CharField(max_length=20, choices=RARITY_CHOICES, default=RARITY_COMMON)
    base_value = models.DecimalField(max_digits=12, decimal_places=2, default=100.00)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} [{self.rarity}]"


class MarketListing(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    item = models.ForeignKey(VirtualItem, on_delete=models.CASCADE, related_name='market_listings')
    seller = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='market_listings')
    price = models.DecimalField(max_digits=14, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)
    rolling_median_price = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    listed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.item.name} - {self.price} gold (Seller: {self.seller.username})"


class TransactionEvent(models.Model):
    TYPE_DIRECT_TRADE = 'DIRECT_TRADE'
    TYPE_AUCTION_BUY = 'AUCTION_BUY'
    TYPE_GOLD_TRANSFER = 'GOLD_TRANSFER'

    TX_TYPES = [
        (TYPE_DIRECT_TRADE, 'Direct Player Trade'),
        (TYPE_AUCTION_BUY, 'Auction House Purchase'),
        (TYPE_GOLD_TRANSFER, 'Direct Gold Transfer'),
    ]

    STATUS_PENDING = 'PENDING'
    STATUS_COMPLETED = 'COMPLETED'
    STATUS_QUARANTINED = 'QUARANTINED'
    STATUS_REJECTED = 'REJECTED'

    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_QUARANTINED, 'Quarantined'),
        (STATUS_REJECTED, 'Rejected'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transaction_type = models.CharField(max_length=30, choices=TX_TYPES, default=TYPE_DIRECT_TRADE)
    sender = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='sent_transactions')
    receiver = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='received_transactions')
    item = models.ForeignKey(VirtualItem, on_delete=models.SET_NULL, null=True, blank=True)
    item_quantity = models.PositiveIntegerField(default=1)
    currency_amount = models.DecimalField(max_digits=18, decimal_places=2, default=0.00)
    unit_price = models.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    hmac_signature = models.CharField(max_length=128, blank=True, default='')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    risk_score = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        # Enforce append-only / write-once immutability except for status update transitions
        if self.pk and TransactionEvent.objects.filter(pk=self.pk).exists():
            existing = TransactionEvent.objects.get(pk=self.pk)
            # Allow status transitions from PENDING to COMPLETED/QUARANTINED/REJECTED
            if existing.status != self.STATUS_PENDING and existing.status != self.status:
                raise PermissionError(f"TransactionEvent {self.pk} is immutable once finalized ({existing.status}).")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.transaction_type}: {self.sender.username} -> {self.receiver.username} ({self.currency_amount} Gold)"


class EscrowQuarantine(models.Model):
    STATUS_HELD = 'HELD'
    STATUS_APPROVED_RELEASED = 'APPROVED_RELEASED'
    STATUS_CONFIRMED_SLASHED = 'CONFIRMED_SLASHED'

    STATUS_CHOICES = [
        (STATUS_HELD, 'Held in Escrow'),
        (STATUS_APPROVED_RELEASED, 'Approved & Released'),
        (STATUS_CONFIRMED_SLASHED, 'Confirmed Fraud & Slashed'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transaction = models.OneToOneField(TransactionEvent, on_delete=models.CASCADE, related_name='quarantine')
    sender = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='quarantine_sent')
    receiver = models.ForeignKey(Account, on_delete=models.CASCADE, related_name='quarantine_received')
    quarantined_currency = models.DecimalField(max_digits=18, decimal_places=2, default=0.00)
    quarantined_item = models.ForeignKey(VirtualItem, on_delete=models.SET_NULL, null=True, blank=True)
    item_quantity = models.PositiveIntegerField(default=1)
    reason = models.TextField()
    risk_score = models.FloatField(default=0.0)
    z_score_velocity = models.FloatField(default=0.0)
    price_deviation_ratio = models.FloatField(default=0.0)
    graph_centrality = models.FloatField(default=0.0)
    ml_anomaly_score = models.FloatField(default=0.0)
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default=STATUS_HELD)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"Quarantine #{self.id} [{self.status}] Score: {self.risk_score:.2f}"


class SecurityAuditLog(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_type = models.CharField(max_length=64)
    actor_id = models.CharField(max_length=64, default='SYSTEM')
    target_id = models.CharField(max_length=64, default='')
    prev_record_hash = models.CharField(max_length=64, default='0' * 64)
    current_hash = models.CharField(max_length=64, editable=False)
    action_payload = models.JSONField(default=dict)
    timestamp = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        ordering = ['timestamp']

    def calculate_hash(self):
        # Canonical string for SHA-256 calculation
        payload_str = json.dumps(self.action_payload, sort_keys=True)
        ts_str = self.timestamp.isoformat() if self.timestamp else timezone.now().isoformat()
        data = f"{self.prev_record_hash}:{ts_str}:{self.event_type}:{self.actor_id}:{self.target_id}:{payload_str}"
        return hashlib.sha256(data.encode('utf-8')).hexdigest()

    def save(self, *args, **kwargs):
        if self.pk and SecurityAuditLog.objects.filter(pk=self.pk).exists():
            raise PermissionError("SecurityAuditLog entries are zero-trust append-only and cannot be mutated.")
        
        if not self.prev_record_hash or self.prev_record_hash == '0' * 64:
            last_record = SecurityAuditLog.objects.order_by('-timestamp').first()
            if last_record:
                self.prev_record_hash = last_record.current_hash
            else:
                self.prev_record_hash = '0' * 64
        
        self.current_hash = self.calculate_hash()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"AuditLog {self.event_type} Hash: {self.current_hash[:12]}..."
