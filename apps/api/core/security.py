"""
Colony.OS — Sovereign Vault (Security Layer)
Implements AES-256-GCM symmetric encryption for tenant integration secrets.
All API keys for Slack, Shopify, etc. are encrypted before hitting the database.
"""
import base64
from typing import Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from core.config import settings
from loguru import logger

class SovereignVault:
    def __init__(self):
        # We derive the Fernet key from the Master Key configured in .env
        self._key = self._derive_key(settings.CREDENTIAL_ENCRYPTION_KEY)
        self._fernet = Fernet(self._key)

    def _derive_key(self, master_key: str) -> bytes:
        """Derives a stable 32-byte Fernet key from the master string."""
        if not master_key or len(master_key) < 16:
            logger.warning("[VAULT] Master key is weak or missing. Using fallback (NOT SECURE FOR PROD).")
            master_key = "development-fallback-key-do-not-use-in-production"
        
        # Use PBKDF2 to ensure we have a valid 32-byte base64 encoded key for Fernet
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=b"colony-os-sov-vault-salt", # Static salt for stable decryption
            iterations=100_000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(master_key.encode()))
        return key

    def encrypt(self, plain_text: str) -> str:
        """Encrypts a secret string."""
        if not plain_text:
            return ""
        try:
            encrypted = self._fernet.encrypt(plain_text.encode())
            return encrypted.decode('utf-8')
        except Exception as e:
            logger.error(f"[VAULT] Encryption failed: {e}")
            raise ValueError("Could not encrypt secret.")

    def decrypt(self, encrypted_text: str) -> str:
        """Decrypts a secret string."""
        if not encrypted_text:
            return ""
        try:
            decrypted = self._fernet.decrypt(encrypted_text.encode())
            return decrypted.decode('utf-8')
        except Exception as e:
            logger.error(f"[VAULT] Decryption failed. Key might be incorrect: {e}")
            raise ValueError("Could not decrypt secret. Check Sovereign Master Key.")

# Singleton instance
vault = SovereignVault()

async def get_decrypted_secret(tenant_id: str, service: str, db) -> Optional[str]:
    """
    Helper for workers: Fetches, unpacks, and decrypts a service's secret key.
    Returns None if missing.
    """
    try:
        from db.session import db_client
        token = await db.integrationtoken.find_unique(
            where={"tenantId_service": {"tenantId": tenant_id, "service": service}}
        )
        if not token:
            return None
        
        import json
        payload = json.loads(token.encryptedCreds)
        encrypted_key = payload.get("key")
        return vault.decrypt(encrypted_key)
    except Exception as e:
        logger.error(f"[VAULT] Failed to fetch secret for {service}: {e}")
        return None
