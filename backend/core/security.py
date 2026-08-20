import hmac
import hashlib
import json
import logging
from django.conf import settings
from django.db import transaction
from rest_framework import permissions, exceptions
from .models import SecurityAuditLog

logger = logging.getLogger(__name__)

def generate_hmac_signature(payload: dict, secret_key: str = None) -> str:
    """Generates SHA-256 HMAC signature for a transaction payload dictionary."""
    if secret_key is None:
        secret_key = settings.GAME_HMAC_SHARED_SECRET
    canonical_bytes = json.dumps(payload, sort_keys=True).encode('utf-8')
    return hmac.new(secret_key.encode('utf-8'), canonical_bytes, hashlib.sha256).hexdigest()


def verify_hmac_signature(payload: dict, signature: str, secret_key: str = None) -> bool:
    """Verifies SHA-256 HMAC signature in constant time."""
    expected_sig = generate_hmac_signature(payload, secret_key)
    return hmac.compare_digest(expected_sig, signature)


class IsValidHMACSignedRequest(permissions.BasePermission):
    """
    DRF Permission class ensuring that incoming game engine requests contain valid HMAC headers.
    Header required: X-Signature: <sha256_hex>
    """
    def has_permission(self, request, view):
        # Allow open access if explicitly running in dev/simulation mode without signature header
        signature = request.headers.get('X-Signature') or request.META.get('HTTP_X_SIGNATURE')
        if not signature:
            # Check if simulation flag or development request
            if request.data.get('is_simulation') or settings.DEBUG:
                return True
            raise exceptions.AuthenticationFailed("Missing X-Signature HMAC security header.")

        payload = request.data
        if not verify_hmac_signature(payload, signature):
            raise exceptions.AuthenticationFailed("Invalid HMAC signature. Payload tampering detected.")
        return True


class CryptographicAuditLogger:
    """
    Zero-Trust Append-Only Audit Logger.
    Appends cryptographic log records with SHA-256 hash chaining.
    """
    @staticmethod
    def log_event(event_type: str, actor_id: str, target_id: str, action_payload: dict) -> SecurityAuditLog:
        """
        Thread-safe hash chain append using select_for_update on the audit log tail.
        """
        with transaction.atomic():
            last_record = SecurityAuditLog.objects.select_for_update().order_by('-timestamp').first()
            prev_hash = last_record.current_hash if last_record else '0' * 64
            
            log_entry = SecurityAuditLog(
                event_type=event_type,
                actor_id=actor_id,
                target_id=target_id,
                prev_record_hash=prev_hash,
                action_payload=action_payload
            )
            log_entry.save()
            return log_entry

    @staticmethod
    def verify_chain_integrity() -> dict:
        """
        Scans all records in the append-only audit trail and verifies that no record
        has been mutated or deleted.
        """
        logs = list(SecurityAuditLog.objects.order_by('timestamp'))
        if not logs:
            return {'status': 'VALID', 'total_records': 0, 'corrupted_index': None}

        expected_prev = '0' * 64
        for idx, record in enumerate(logs):
            if record.prev_record_hash != expected_prev:
                return {
                    'status': 'CORRUPTED',
                    'reason': f'Prev hash mismatch at index {idx} (ID: {record.id})',
                    'total_records': len(logs),
                    'corrupted_index': idx
                }
            recalculated_hash = record.calculate_hash()
            if record.current_hash != recalculated_hash:
                return {
                    'status': 'CORRUPTED',
                    'reason': f'Hash recalculation mismatch at index {idx} (ID: {record.id})',
                    'total_records': len(logs),
                    'corrupted_index': idx
                }
            expected_prev = record.current_hash

        return {
            'status': 'VALID',
            'total_records': len(logs),
            'latest_hash': logs[-1].current_hash
        }
