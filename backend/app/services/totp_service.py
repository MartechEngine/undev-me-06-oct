"""
TOTP (Time-based One-Time Password) Service

Handles 2FA enrollment, verification, and backup code management.
"""
import pyotp
import qrcode
import secrets
import string
from io import BytesIO
from typing import List, Optional, Tuple
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.core.config import settings
from app.core.logging import get_logger
from app.models.user import User
from app.models.totp import TOTPSecret, BackupCode

logger = get_logger(__name__)


class TOTPService:
    """Service for managing TOTP 2FA operations."""
    
    def __init__(self, db: Session):
        self.db = db
    
    def generate_totp_secret(self, user: User) -> Tuple[str, str]:
        """
        Generate a new TOTP secret for a user.
        Returns (secret, provisioning_uri).
        """
        secret = pyotp.random_base32()
        
        # Create TOTP object
        totp = pyotp.TOTP(secret)
        
        # Generate provisioning URI for QR code
        provisioning_uri = totp.provisioning_uri(
            name=user.email,
            issuer_name=getattr(settings, 'APP_NAME', 'Martech Engine')
        )
        
        return secret, provisioning_uri
    
    def generate_qr_code(self, provisioning_uri: str) -> bytes:
        """Generate QR code image for TOTP setup."""
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(provisioning_uri)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert to bytes
        img_buffer = BytesIO()
        img.save(img_buffer, format='PNG')
        return img_buffer.getvalue()
    
    def verify_totp_token(self, secret: str, token: str, window: int = 1) -> bool:
        """
        Verify a TOTP token against a secret.
        Window allows for clock drift tolerance.
        """
        try:
            totp = pyotp.TOTP(secret)
            return totp.verify(token, valid_window=window)
        except Exception as e:
            logger.error(f"TOTP verification error: {e}")
            return False
    
    def enroll_user_totp(self, user_id: int) -> Tuple[str, str, List[str]]:
        """
        Enroll a user in TOTP 2FA.
        Returns (secret, provisioning_uri, backup_codes).
        """
        user = self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError("User not found")
        
        # Generate TOTP secret
        secret, provisioning_uri = self.generate_totp_secret(user)
        
        # Generate backup codes
        backup_codes = self.generate_backup_codes()
        
        # Store in database (not yet verified)
        totp_secret = TOTPSecret(
            user_id=user_id,
            secret=secret,
            is_verified=False,
            created_at=datetime.utcnow()
        )
        self.db.add(totp_secret)
        
        # Store backup codes
        for code in backup_codes:
            backup_code = BackupCode(
                user_id=user_id,
                code_hash=self._hash_backup_code(code),
                is_used=False,
                created_at=datetime.utcnow()
            )
            self.db.add(backup_code)
        
        self.db.commit()
        
        logger.info(f"TOTP enrollment initiated for user {user_id}")
        return secret, provisioning_uri, backup_codes
    
    def verify_and_activate_totp(self, user_id: int, token: str) -> bool:
        """
        Verify TOTP token and activate 2FA for user.
        """
        totp_secret = self.db.query(TOTPSecret).filter(
            TOTPSecret.user_id == user_id,
            TOTPSecret.is_verified == False
        ).first()
        
        if not totp_secret:
            return False
        
        if self.verify_totp_token(totp_secret.secret, token):
            # Activate TOTP
            totp_secret.is_verified = True
            totp_secret.verified_at = datetime.utcnow()
            
            # Update user 2FA status
            user = self.db.query(User).filter(User.id == user_id).first()
            if user:
                user.is_2fa_enabled = True
            
            self.db.commit()
            logger.info(f"TOTP activated for user {user_id}")
            return True
        
        return False
    
    def verify_user_totp(self, user_id: int, token: str) -> bool:
        """Verify TOTP token for an enrolled user."""
        totp_secret = self.db.query(TOTPSecret).filter(
            TOTPSecret.user_id == user_id,
            TOTPSecret.is_verified == True
        ).first()
        
        if not totp_secret:
            return False
        
        return self.verify_totp_token(totp_secret.secret, token)
    
    def verify_backup_code(self, user_id: int, code: str) -> bool:
        """Verify and consume a backup code."""
        code_hash = self._hash_backup_code(code)
        
        backup_code = self.db.query(BackupCode).filter(
            BackupCode.user_id == user_id,
            BackupCode.code_hash == code_hash,
            BackupCode.is_used == False
        ).first()
        
        if backup_code:
            # Mark as used
            backup_code.is_used = True
            backup_code.used_at = datetime.utcnow()
            self.db.commit()
            
            logger.info(f"Backup code used for user {user_id}")
            return True
        
        return False
    
    def generate_backup_codes(self, count: int = 10) -> List[str]:
        """Generate backup codes for 2FA recovery."""
        codes = []
        for _ in range(count):
            # Generate 8-character alphanumeric code
            code = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(8))
            codes.append(code)
        return codes
    
    def regenerate_backup_codes(self, user_id: int) -> List[str]:
        """Regenerate backup codes for a user (invalidates old ones)."""
        # Invalidate existing backup codes
        self.db.query(BackupCode).filter(
            BackupCode.user_id == user_id,
            BackupCode.is_used == False
        ).update({"is_used": True, "used_at": datetime.utcnow()})
        
        # Generate new codes
        new_codes = self.generate_backup_codes()
        
        # Store new codes
        for code in new_codes:
            backup_code = BackupCode(
                user_id=user_id,
                code_hash=self._hash_backup_code(code),
                is_used=False,
                created_at=datetime.utcnow()
            )
            self.db.add(backup_code)
        
        self.db.commit()
        logger.info(f"Backup codes regenerated for user {user_id}")
        return new_codes
    
    def disable_totp(self, user_id: int) -> bool:
        """Disable TOTP 2FA for a user."""
        # Remove TOTP secrets
        self.db.query(TOTPSecret).filter(TOTPSecret.user_id == user_id).delete()
        
        # Remove backup codes
        self.db.query(BackupCode).filter(BackupCode.user_id == user_id).delete()
        
        # Update user 2FA status
        user = self.db.query(User).filter(User.id == user_id).first()
        if user:
            user.is_2fa_enabled = False
        
        self.db.commit()
        logger.info(f"TOTP disabled for user {user_id}")
        return True
    
    def _hash_backup_code(self, code: str) -> str:
        """Hash a backup code for secure storage."""
        import hashlib
        return hashlib.sha256(code.encode()).hexdigest()
