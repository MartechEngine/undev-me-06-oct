from typing import Optional
import secrets
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    DATABASE_URL: str
    REDIS_URL: str
    SECRET_KEY: str = secrets.token_urlsafe(32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_TTL_DAYS: int = 30
    PASSWORD_RESET_TOKEN_TTL_MINUTES: int = 30
    DEV_MODE: bool = True
    # When True, the app will attempt to auto-create DB schema on startup in DEV.
    # Keep False by default to avoid duplicate index/table errors against existing DBs.
    DEV_AUTO_CREATE_SCHEMA: bool = False
    VERIFICATION_TOKEN_TTL_HOURS: int = 24
    WELCOME_BONUS_CREDITS: int = 500
    MAX_ACTIVE_PROJECTS_PER_USER: int = 10
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json" # "json" or "console"

    # API base prefix (used by tests and routers)
    API_V1_STR: str = "/api/v1"

    # Email / SMTP settings
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USE_TLS: bool = True
    SMTP_USERNAME: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    SMTP_FROM: str = "no-reply@localhost"

    # Frontend base URL for building deep links (verification links, etc.)
    FRONTEND_BASE_URL: str = "http://localhost:3000"

    # File uploads (shared between web and worker via project bind mount)
    UPLOAD_DIR: str = "uploads"

    # Storage (Phase 1.1 — Stores & Keys)
    # Provider can be "local" or "gcs". Local is default for dev/test.
    STORAGE_PROVIDER: str = "local"
    # Local storage base directory (relative to project root inside container)
    LOCAL_STORAGE_DIR: str = "local_storage"
    # GCS buckets and credentials (used when STORAGE_PROVIDER="gcs")
    GCS_BUCKET_RAW: Optional[str] = None
    GCS_BUCKET_PROJECT: Optional[str] = None
    GOOGLE_APPLICATION_CREDENTIALS: Optional[str] = None

    # Imports simulation gate (Phase 0.11/1.1 testing): when True, endpoints simulate
    # import job progress in-process to drive state changes without a Celery worker.
    # Default True for dev/test; set False when running a worker to avoid double-processing.
    IMPORTS_SIMULATE_IN_APP: bool = True
    
    # Test mode for synchronous task execution (bypasses Celery)
    TEST_SYNC_MODE: bool = False

    # Docker-First Development Mode Toggles
    USE_MOCK_APIS: bool = True
    AUTO_VERIFY_USERS: bool = True
    SKIP_EMAIL_VERIFICATION: bool = True
    GRANT_WELCOME_CREDITS: bool = True
    USE_MOCK_RAZORPAY: bool = True
    USE_MOCK_GOOGLE_CLOUD: bool = True
    USE_MOCK_SERP_API: bool = True
    USE_MOCK_EMAIL_SERVICE: bool = True
    
    # Local LLM for development
    # When enabled (in DEV_MODE), VertexAIService will route to a local LLM provider
    # for text generation and embeddings.
    USE_LOCAL_LLM: bool = False
    LOCAL_LLM_PROVIDER: str = "ollama"  # ollama | openai_compatible (future)
    LOCAL_LLM_BASE_URL: Optional[str] = None  # e.g., http://host.docker.internal:11434
    LOCAL_LLM_TEXT_MODEL: Optional[str] = None
    LOCAL_LLM_EMBEDDINGS_MODEL: Optional[str] = None
    LOCAL_LLM_API_KEY: Optional[str] = None  # For openai/openai_compatible providers
    
    # RAG API for local LLM via Docker
    RAG_API_URL: str = "http://rag-api:8000"  # Local RAG API service in Docker
    
    # AI enrichment feature flags
    # When enabled, the orchestration AI_ENRICHMENT stage will call the AI provider
    # (local LLM in DEV when USE_LOCAL_LLM is True; otherwise Vertex AI/mock).
    USE_VERTEX_AI_ENRICHMENT: bool = True
    
    # MailHog Configuration for Email Testing
    MAILHOG_HOST: str = "mailhog"
    MAILHOG_PORT: int = 1025
    MAILHOG_WEB_PORT: int = 8025

    # Payment system configuration
    PAYMENTS_DEV_MODE: bool = True
    PAYMENT_CURRENCY: str = "USD"
    CREDIT_VALUE_USD: float = 0.10
    PAYMENT_TIMEOUT_MINUTES: int = 15
    
    # Razorpay configuration
    RAZORPAY_KEY_ID: Optional[str] = None
    RAZORPAY_KEY_SECRET: Optional[str] = None
    RAZORPAY_WEBHOOK_SECRET: Optional[str] = None
    
    # PayPal configuration
    PAYPAL_CLIENT_ID: Optional[str] = None
    PAYPAL_CLIENT_SECRET: Optional[str] = None
    PAYPAL_WEBHOOK_ID: Optional[str] = None
    PAYPAL_MODE: str = "sandbox"  # or "live"
    USE_MOCK_PAYPAL: bool = True

    # Credit System - Append-Only Ledger Configuration
    CREDIT_RESERVATION_TTL_SECONDS: int = 7200  # 2 hours default hold TTL
    CREDIT_LEDGER_AUDIT_ENABLED: bool = True
    CREDIT_TRANSACTION_BATCH_SIZE: int = 100
    CREDIT_CLEANUP_INTERVAL_HOURS: int = 24
    CREDIT_RESERVATION_CLEANUP_ENABLED: bool = True
    # Reservation extension worker (extends near-expiry holds for long scans)
    CREDIT_RESERVATION_EXTENSION_ENABLED: bool = True
    CREDIT_RESERVATION_EXTENSION_INTERVAL_SECONDS: int = 120  # run every 2 minutes
    CREDIT_RESERVATION_EXTENSION_THRESHOLD_SECONDS: int = 900  # extend holds expiring within 15 minutes
    CREDIT_RESERVATION_EXTENSION_SECONDS: int = 3600  # extend by 1 hour
    
    # Single-Flight Job Processing
    EXTERNAL_API_JOB_TTL_SECONDS: int = 3600  # 1 hour
    EXTERNAL_API_RETRY_MAX_ATTEMPTS: int = 3
    EXTERNAL_API_RETRY_DELAY_SECONDS: int = 60
    EXTERNAL_API_WORKER_TIMEOUT_SECONDS: int = 300
    
    # Data Banks and Caching
    DATA_BANK_TTL_HOURS: int = 168  # 1 week
    DATA_BANK_CLEANUP_INTERVAL_HOURS: int = 6
    CACHE_WARMING_ENABLED: bool = True
    GLOBAL_DATA_REUSE_ENABLED: bool = True
    
    # Embeddings configuration (DB column expects 1536 by default)
    # When using local embeddings models with different dimensions (e.g., 768),
    # vectors will be padded/truncated to this size before storage/search.
    EMBEDDING_VECTOR_DIM: int = 1536

    # RAG API integration (feature-flagged)
    # When enabled, ProjectMemoryService will route ingestion and retrieval to rag-api.
    USE_RAG_API: bool = False
    RAG_API_BASE_URL: Optional[str] = None  # e.g., http://rag-api:8100

    # Async crawler & dedupe
    # PERFORMANCE FIX 2025-09-30: Enabled async crawler for 10-20x speedup
    USE_ASYNC_CRAWLER: bool = True
    VISITED_DEDUPE_TTL_SECONDS: int = 86400  # 1 day

    # Scan Orchestration
    SCAN_STATE_MACHINE_ENABLED: bool = True
    # PERFORMANCE FIX 2025-09-30: Reduced timeout from 30min to 10min
    SCAN_SUBTASK_TIMEOUT_SECONDS: int = 600  # 10 minutes
    SCAN_MAX_CONCURRENT_SUBTASKS: int = 5
    SCAN_PROGRESS_UPDATE_INTERVAL_SECONDS: int = 10
    
    # PHASE 2: Scan Type Configuration (2025-09-30)
    # Quick scan: Fast health check (2-5 minutes)
    CRAWL_MAX_PAGES_QUICK: int = 25
    CRAWL_MAX_DEPTH_QUICK: int = 1
    PSI_SAMPLE_SIZE_QUICK: int = 3
    
    # Standard scan: Regular audit (5-10 minutes)
    CRAWL_MAX_PAGES_STANDARD: int = 50
    CRAWL_MAX_DEPTH_STANDARD: int = 2
    PSI_SAMPLE_SIZE_STANDARD: int = 5
    
    # Deep scan: Comprehensive analysis (10-20 minutes)
    CRAWL_MAX_PAGES_DEEP: int = 100
    CRAWL_MAX_DEPTH_DEEP: int = 3
    PSI_SAMPLE_SIZE_DEEP: int = 10
    
    # Crawl delay (applies to all scan types)
    CRAWL_DELAY_SECONDS: float = 0.3
    
    # Provider rate limiting (Phase 3 scaffolding)
    # Default allowed requests per second if no per-provider override is set.
    RATE_LIMIT_RPS_DEFAULT: int = 5
    # JSON string mapping provider name -> rps (e.g., '{"psi": 2, "serp": 1}')
    RATE_LIMIT_OVERRIDES_JSON: Optional[str] = None

    # pydantic v2 settings config
    # Allow extra env keys in .env (dev convenience) so tests don't fail on unknown variables.
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

settings = Settings()




