from rest_framework import serializers
from .models import Account, VirtualItem, MarketListing, TransactionEvent, EscrowQuarantine, SecurityAuditLog

class AccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ['id', 'username', 'email', 'gold_balance', 'risk_status', 'risk_score', 'is_flagged', 'account_role', 'created_at', 'updated_at']


class VirtualItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = VirtualItem
        fields = ['id', 'name', 'item_type', 'rarity', 'base_value', 'created_at']


class MarketListingSerializer(serializers.ModelSerializer):
    item_detail = VirtualItemSerializer(source='item', read_only=True)
    seller_username = serializers.CharField(source='seller.username', read_only=True)

    class Meta:
        model = MarketListing
        fields = ['id', 'item', 'item_detail', 'seller', 'seller_username', 'price', 'quantity', 'is_active', 'rolling_median_price', 'listed_at']


class TransactionEventSerializer(serializers.ModelSerializer):
    sender_username = serializers.CharField(source='sender.username', read_only=True)
    receiver_username = serializers.CharField(source='receiver.username', read_only=True)
    item_name = serializers.CharField(source='item.name', read_only=True, default=None)

    class Meta:
        model = TransactionEvent
        fields = [
            'id', 'transaction_type', 'sender', 'sender_username', 'receiver', 'receiver_username',
            'item', 'item_name', 'item_quantity', 'currency_amount', 'unit_price', 'status',
            'risk_score', 'created_at'
        ]


class EscrowQuarantineSerializer(serializers.ModelSerializer):
    sender_username = serializers.CharField(source='sender.username', read_only=True)
    receiver_username = serializers.CharField(source='receiver.username', read_only=True)
    item_name = serializers.CharField(source='quarantined_item.name', read_only=True, default=None)
    sender_role = serializers.CharField(source='sender.account_role', read_only=True)
    receiver_role = serializers.CharField(source='receiver.account_role', read_only=True)

    class Meta:
        model = EscrowQuarantine
        fields = [
            'id', 'transaction', 'sender', 'sender_username', 'sender_role', 'receiver', 'receiver_username', 'receiver_role',
            'quarantined_currency', 'quarantined_item', 'item_name', 'item_quantity',
            'reason', 'risk_score', 'z_score_velocity', 'price_deviation_ratio',
            'graph_centrality', 'ml_anomaly_score', 'status', 'created_at', 'resolved_at'
        ]


class SecurityAuditLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SecurityAuditLog
        fields = ['id', 'event_type', 'actor_id', 'target_id', 'prev_record_hash', 'current_hash', 'action_payload', 'timestamp']


class TransactionIngestSerializer(serializers.Serializer):
    sender_id = serializers.UUIDField()
    receiver_id = serializers.UUIDField()
    transaction_type = serializers.ChoiceField(choices=TransactionEvent.TX_TYPES, default=TransactionEvent.TYPE_DIRECT_TRADE)
    currency_amount = serializers.DecimalField(max_digits=18, decimal_places=2, default=0.00)
    item_id = serializers.UUIDField(required=False, allow_null=True)
    item_quantity = serializers.IntegerField(default=1, min_value=1)
    unit_price = serializers.DecimalField(max_digits=14, decimal_places=2, default=0.00)
    is_simulation = serializers.BooleanField(default=False, required=False)
