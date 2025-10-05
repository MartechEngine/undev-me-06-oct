"""
Application settings and configuration management.
Extends the base config with application-specific settings and validation.
"""
from typing import Dict, Any, Optional
from .config import settings as base_settings

class ApplicationSettings:
    """Extended application settings with validation and computed properties."""
    
    def __init__(self):
        self.base = base_settings
    
    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.base.DEV_MODE
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return not self.base.DEV_MODE
    
    @property
    def database_config(self) -> Dict[str, Any]:
        """Get database configuration."""
        return {
            "url": self.base.DATABASE_URL,
            "echo": self.is_development,
            "pool_pre_ping": True,
            "pool_recycle": 300,
        }
    
    @property
    def redis_config(self) -> Dict[str, Any]:
        """Get Redis configuration."""
        return {
            "url": self.base.REDIS_URL,
            "decode_responses": True,
            "socket_connect_timeout": 5,
            "socket_timeout": 5,
        }
    
    @property
    def cors_config(self) -> Dict[str, Any]:
        """Get CORS configuration."""
        if self.is_development:
            return {
                "allow_origins": [
                    "http://localhost:3000",
                    "http://127.0.0.1:3000",
                    "http://localhost:5173",
                    "http://127.0.0.1:5173",
                ],
                "allow_credentials": True,
                "allow_methods": ["*"],
                "allow_headers": ["*"],
            }
        else:
            # Production CORS should be more restrictive
            return {
                "allow_origins": [self.base.FRONTEND_BASE_URL],
                "allow_credentials": True,
                "allow_methods": ["GET", "POST", "PUT", "DELETE", "PATCH"],
                "allow_headers": ["Authorization", "Content-Type"],
            }
    
    @property
    def jwt_config(self) -> Dict[str, Any]:
        """Get JWT configuration."""
        return {
            "secret_key": self.base.SECRET_KEY,
            "algorithm": self.base.ALGORITHM,
            "access_token_expire_minutes": self.base.ACCESS_TOKEN_EXPIRE_MINUTES,
        }
    
    @property
    def email_config(self) -> Dict[str, Any]:
        """Get email configuration."""
        if self.base.USE_MOCK_EMAIL_SERVICE:
            return {
                "backend": "mailhog",
                "host": self.base.MAILHOG_HOST,
                "port": self.base.MAILHOG_PORT,
                "use_tls": False,
                "username": None,
                "password": None,
                "from_email": self.base.SMTP_FROM,
            }
        else:
            return {
                "backend": "smtp",
                "host": self.base.SMTP_HOST,
                "port": self.base.SMTP_PORT,
                "use_tls": self.base.SMTP_USE_TLS,
                "username": self.base.SMTP_USERNAME,
                "password": self.base.SMTP_PASSWORD,
                "from_email": self.base.SMTP_FROM,
            }
    
    @property
    def storage_config(self) -> Dict[str, Any]:
        """Get storage configuration."""
        if self.base.STORAGE_PROVIDER == "local":
            return {
                "provider": "local",
                "base_dir": self.base.LOCAL_STORAGE_DIR,
            }
        elif self.base.STORAGE_PROVIDER == "gcs":
            return {
                "provider": "gcs",
                "bucket_raw": self.base.GCS_BUCKET_RAW,
                "bucket_project": self.base.GCS_BUCKET_PROJECT,
                "credentials": self.base.GOOGLE_APPLICATION_CREDENTIALS,
            }
        else:
            raise ValueError(f"Unsupported storage provider: {self.base.STORAGE_PROVIDER}")
    
    @property
    def mock_services_enabled(self) -> Dict[str, bool]:
        """Get mock services configuration."""
        return {
            "apis": self.base.USE_MOCK_APIS,
            "razorpay": self.base.USE_MOCK_RAZORPAY,
            "google_cloud": self.base.USE_MOCK_GOOGLE_CLOUD,
            "serp_api": self.base.USE_MOCK_SERP_API,
            "email": self.base.USE_MOCK_EMAIL_SERVICE,
        }
    
    def validate_config(self) -> None:
        """Validate configuration settings."""
        errors = []
        
        # Required settings validation
        if not self.base.DATABASE_URL:
            errors.append("DATABASE_URL is required")
        
        if not self.base.REDIS_URL:
            errors.append("REDIS_URL is required")
        
        if not self.base.SECRET_KEY or self.base.SECRET_KEY == "your-secret-key":
            errors.append("SECRET_KEY must be set to a secure value")
        
        # Production-specific validation
        if self.is_production:
            if self.base.DEV_MODE:
                errors.append("DEV_MODE should be False in production")
            
            if any(self.mock_services_enabled.values()):
                errors.append("Mock services should be disabled in production")
            
            if not self.base.SMTP_HOST and not self.base.USE_MOCK_EMAIL_SERVICE:
                errors.append("SMTP_HOST is required in production")
        
        if errors:
            raise ValueError(f"Configuration validation failed: {', '.join(errors)}")

# Global application settings instance
app_settings = ApplicationSettings()




