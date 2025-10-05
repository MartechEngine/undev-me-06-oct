# Improved Database Architecture

## Overview
Enhanced database schema incorporating patterns from old architecture with Docker-first development approach, single-flight job processing, and sophisticated caching strategies.

## 1. Database Extensions and Setup

```sql
-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS pgcrypto; -- for gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS vector;   -- pgvector for embeddings
CREATE EXTENSION IF NOT EXISTS pg_trgm;  -- for text search
CREATE EXTENSION IF NOT EXISTS btree_gin; -- for composite indexes
```

## 2. Core User and Authentication Schema

```sql
-- Users table with enhanced security tracking
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    password_changed_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_login_at TIMESTAMP WITH TIME ZONE,
    failed_login_attempts INTEGER DEFAULT 0,
    locked_until TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_active_verified ON users(is_active, is_verified);

-- Email verification tokens
CREATE TABLE verification_tokens (
    id SERIAL PRIMARY KEY,
    user_id INTEGER UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    token VARCHAR(128) UNIQUE NOT NULL,
    token_type VARCHAR(50) NOT NULL DEFAULT 'email_verification', -- 'email_verification', 'password_reset'
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    used_at TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_verification_tokens_token ON verification_tokens(token);
CREATE INDEX idx_verification_tokens_expires ON verification_tokens(expires_at);
```

## 3. Credit System (Append-Only Ledger Pattern)

```sql
-- Credit ledger as single source of truth (append-only)
CREATE TABLE credit_ledger (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    change INTEGER NOT NULL, -- Positive for additions, negative for deductions
    new_balance INTEGER NOT NULL, -- Running balance after this transaction
    reason VARCHAR(50) NOT NULL, -- 'welcome_bonus', 'pack_purchase', 'scan_cost', 'refund'
    notes TEXT, -- Optional details, e.g., "scan_id: 123", "order_id: xyz"
    reference_id VARCHAR(100), -- External reference (order_id, scan_id, etc.)
    metadata JSONB DEFAULT '{}'::jsonb, -- Additional structured data
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX idx_credit_ledger_user_id ON credit_ledger (user_id);
CREATE INDEX idx_credit_ledger_user_created ON credit_ledger (user_id, created_at DESC);
CREATE INDEX idx_credit_ledger_reference ON credit_ledger (reference_id) WHERE reference_id IS NOT NULL;

-- Ensure welcome bonus is only granted once per user
CREATE UNIQUE INDEX idx_unique_welcome_bonus ON credit_ledger (user_id, reason) WHERE (reason = 'welcome_bonus');

-- Credit packs (SKUs for purchase)
CREATE TABLE credit_packs (
    id SERIAL PRIMARY KEY,
    sku VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    credits INTEGER NOT NULL CHECK (credits > 0),
    price_cents INTEGER NOT NULL CHECK (price_cents > 0),
    currency VARCHAR(3) NOT NULL DEFAULT 'INR',
    is_active BOOLEAN DEFAULT TRUE,
    sort_order INTEGER DEFAULT 0,
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Credit reservations for atomic operations
CREATE TABLE credit_reservations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    amount INTEGER NOT NULL CHECK (amount > 0),
    reason VARCHAR(50) NOT NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'committed', 'released')),
    metadata JSONB DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMPTZ NOT NULL,
    committed_at TIMESTAMPTZ,
    released_at TIMESTAMPTZ
);

CREATE INDEX idx_reservations_user ON credit_reservations(user_id);
CREATE INDEX idx_reservations_status ON credit_reservations(status);
CREATE INDEX idx_reservations_expires ON credit_reservations(expires_at);

-- Function to get current user balance
CREATE OR REPLACE FUNCTION get_user_balance(p_user_id INTEGER) RETURNS INTEGER AS $$
DECLARE
    current_balance INTEGER;
BEGIN
    SELECT COALESCE(SUM(change), 0) INTO current_balance
    FROM credit_ledger
    WHERE user_id = p_user_id;

    RETURN current_balance;
END;
$$ LANGUAGE plpgsql;

### Idempotency: Welcome Bonus Uniqueness
The credit ledger enforces that the welcome bonus is granted at most once per user. This is implemented via a partial unique index on `(user_id, reason)` for `reason = 'welcome_bonus'`, ensuring retries or concurrent flows do not duplicate the bonus. Application logic should treat the resulting unique-violation as a no-op and proceed without error.

## 4. Payment Orders (Razorpay Integration)

```sql
CREATE TYPE payment_status AS ENUM ('pending', 'completed', 'failed', 'refunded', 'canceled');

CREATE TABLE payment_orders (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    credit_pack_sku VARCHAR(50) NOT NULL REFERENCES credit_packs(sku),
    status payment_status NOT NULL DEFAULT 'pending',
    currency VARCHAR(10) NOT NULL DEFAULT 'INR',
    amount_subunits INTEGER NOT NULL CHECK (amount_subunits > 0),
    credits_to_grant INTEGER NOT NULL CHECK (credits_to_grant > 0),
    
    -- Razorpay fields
    razorpay_order_id VARCHAR(100) UNIQUE NOT NULL,
    razorpay_payment_id VARCHAR(100) UNIQUE,
    razorpay_signature VARCHAR(255),
    receipt VARCHAR(100),
    
    -- Idempotency and webhook processing
    idempotency_key VARCHAR(100),
    webhook_processed_at TIMESTAMP WITH TIME ZONE,
    webhook_attempts INTEGER DEFAULT 0,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_payment_orders_user ON payment_orders(user_id);
CREATE INDEX idx_payment_orders_status ON payment_orders(status);
CREATE INDEX idx_payment_orders_razorpay_order ON payment_orders(razorpay_order_id);
CREATE INDEX idx_payment_orders_created ON payment_orders(created_at DESC);

### Gateway Strategy
- Razorpay is the current locked-in vendor for payments.
- Keep a pluggable adapter interface to enable future gateways with minimal disruption.
- Suggested interface (conceptual): `estimate(order)`, `create_order(order)`, `capture(payment_id)`, `refund(payment_id, amount)`, `verify_signature(payload, signature)`.
- Store `provider` on orders and webhooks to support multi-gateway coexistence.

### Webhook Idempotency & Ledger Reconciliation
- Verify webhook signatures (vendor-specific) and enforce idempotency via unique event IDs.
- On `payment_authorized`/`captured`:
  - Reconcile against `payment_orders` by `provider_order_id` and `status`.
  - Move credits from reservation to committed in the append-only ledger.
- On `failed`/`refunded`:
  - Update order status; refund or release reserved credits accordingly.
- All transitions are append-only; retries must be safe (treat unique-violations as no-ops).
```

## 5. Projects and Domain Management

```sql
CREATE TABLE projects (
    id BIGSERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    domain VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(50) DEFAULT 'active' CHECK (status IN ('active', 'paused', 'archived')),
    
    -- Domain validation
    domain_verified BOOLEAN DEFAULT FALSE,
    domain_verification_token VARCHAR(128),
    domain_verification_method VARCHAR(50), -- 'dns', 'file', 'meta_tag'
    domain_verified_at TIMESTAMP WITH TIME ZONE,
    
    -- Project settings
    settings JSONB DEFAULT '{}'::jsonb,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_projects_user ON projects(user_id);
CREATE INDEX idx_projects_domain ON projects(domain);
CREATE INDEX idx_projects_status ON projects(status);
CREATE UNIQUE INDEX idx_projects_user_domain ON projects(user_id, domain);
```

## 6. Data Banks and Caching (Single-Flight Pattern)

```sql
-- External API job queue with single-flight pattern
CREATE TABLE external_api_jobs (
    id BIGSERIAL PRIMARY KEY,
    key TEXT NOT NULL, -- canonical (provider:endpoint:params_hash)
    provider TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    params_hash VARCHAR(64) NOT NULL,
    request_json JSONB NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('queued','running','succeeded','failed','canceled')),
    owner_worker TEXT,
    attempts SMALLINT NOT NULL DEFAULT 0,
    max_attempts SMALLINT NOT NULL DEFAULT 3,
    last_error TEXT,
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Unique while active to enforce single-flight
CREATE UNIQUE INDEX uq_external_api_jobs_key_active
    ON external_api_jobs(key)
    WHERE status IN ('queued','running');
CREATE INDEX idx_jobs_key ON external_api_jobs(provider, endpoint, params_hash);
CREATE INDEX idx_jobs_status ON external_api_jobs(status, created_at);

-- External API payloads (global/project-scoped reuse)
CREATE TABLE external_api_payloads (
    id BIGSERIAL PRIMARY KEY,
    provider TEXT NOT NULL,
    endpoint TEXT NOT NULL,
    params_hash VARCHAR(64) NOT NULL,
    fetched_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ttl_expires_at TIMESTAMPTZ NOT NULL,
    license_enforced BOOLEAN NOT NULL DEFAULT TRUE,
    
    -- Storage
    gcs_uri TEXT NOT NULL,
    checksum_sha256 CHAR(64) NOT NULL,
    content_size_bytes BIGINT,
    
    -- Ownership and costs
    owner_project_id BIGINT REFERENCES projects(id) ON DELETE SET NULL,
    cost_units INTEGER DEFAULT 0,
    cost_cents INTEGER DEFAULT 0,
    
    -- Metadata and metrics
    derived_metrics JSONB DEFAULT '{}'::jsonb,
    access_count INTEGER DEFAULT 0,
    last_accessed_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_payload_by_key_time
    ON external_api_payloads(provider, endpoint, params_hash, fetched_at);
CREATE INDEX idx_payload_lookup
    ON external_api_payloads(provider, endpoint, params_hash, fetched_at DESC);
CREATE INDEX idx_payload_ttl ON external_api_payloads(ttl_expires_at);
CREATE INDEX idx_payload_project ON external_api_payloads(owner_project_id) WHERE owner_project_id IS NOT NULL;

-- Crawled pages
CREATE TABLE crawled_pages (
    id BIGSERIAL PRIMARY KEY,
    project_id BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    url TEXT NOT NULL,
    url_checksum CHAR(40) NOT NULL, -- sha1(url) for deduplication
    
    -- Crawl results
    http_status INTEGER,
    robots_allowed BOOLEAN DEFAULT TRUE,
    content_type VARCHAR(100),
    content_length BIGINT,
    
    -- Timing
    last_crawled_at TIMESTAMPTZ,
    crawl_duration_ms INTEGER,
    
    -- Metadata
    metadata JSONB DEFAULT '{}'::jsonb,
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_crawled_pages_project_url
    ON crawled_pages(project_id, url_checksum);
CREATE INDEX idx_crawled_pages_recent
    ON crawled_pages(project_id, last_crawled_at DESC);
CREATE INDEX idx_crawled_pages_status
    ON crawled_pages(project_id, http_status);

-- Page assets (screenshots, HAR, filmstrip, etc.)
CREATE TABLE page_assets (
    id BIGSERIAL PRIMARY KEY,
    project_id BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    page_id BIGINT REFERENCES crawled_pages(id) ON DELETE CASCADE,
    asset_type TEXT NOT NULL, -- 'screenshot', 'har', 'filmstrip', 'pdf', 'lighthouse'
    
    -- Storage
    gcs_uri TEXT NOT NULL,
    checksum_sha256 CHAR(64) NOT NULL,
    file_size_bytes BIGINT,
    
    -- Metadata
    metadata JSONB DEFAULT '{}'::jsonb,
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_page_assets_page ON page_assets(page_id);
CREATE INDEX idx_page_assets_project ON page_assets(project_id, asset_type);
CREATE UNIQUE INDEX uq_page_assets_checksum
    ON page_assets(project_id, checksum_sha256);
```

## 7. Scan Results and Orchestration

```sql
-- Scan results with state machine
CREATE TABLE scan_results (
    id BIGSERIAL PRIMARY KEY,
    project_id BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    scan_id UUID NOT NULL DEFAULT gen_random_uuid(),
    page_id BIGINT REFERENCES crawled_pages(id) ON DELETE SET NULL,
    
    -- State machine
    status TEXT NOT NULL CHECK (status IN ('queued','reserving_credits','running_subtasks','aggregating','ai_enrichment','scoring','completed','failed','canceled')),
    attempt SMALLINT NOT NULL DEFAULT 1,
    max_attempts SMALLINT NOT NULL DEFAULT 3,
    
    -- Results
    scores_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    metrics_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    insights_json JSONB NOT NULL DEFAULT '{}'::jsonb,
    
    -- Budget tracking
    budget_credits INTEGER,
    credits_reserved INTEGER DEFAULT 0,
    credits_committed INTEGER DEFAULT 0,
    credits_saved INTEGER DEFAULT 0,
    
    -- Timing
    started_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,
    
    -- Error handling
    error_message TEXT,
    error_details JSONB,
    
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX uq_scan_results_scan_page
    ON scan_results(scan_id, page_id);
CREATE INDEX idx_scan_results_status
    ON scan_results(project_id, status, started_at DESC);
CREATE INDEX idx_scan_results_project_recent
    ON scan_results(project_id, created_at DESC);

-- Scan subtasks for orchestration
CREATE TABLE scan_subtasks (
    id BIGSERIAL PRIMARY KEY,
    scan_id UUID NOT NULL,
    subtask_type TEXT NOT NULL, -- 'crawl', 'pagespeed', 'gsc', 'serp', 'analyzer'
    subtask_key TEXT NOT NULL, -- unique key within scan (e.g., 'pagespeed_mobile')
    
    status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued','running','completed','failed','skipped')),
    
    -- Results
    result_data JSONB DEFAULT '{}'::jsonb,
    
    -- Cost tracking
    credits_estimated INTEGER DEFAULT 0,
    credits_actual INTEGER DEFAULT 0,
    cache_hit BOOLEAN DEFAULT FALSE,
    
    -- Timing
    started_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    duration_ms INTEGER,
    
    -- Error handling
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    
    created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (scan_id) REFERENCES scan_results(scan_id) ON DELETE CASCADE
);

CREATE UNIQUE INDEX uq_scan_subtasks_scan_key
    ON scan_subtasks(scan_id, subtask_key);
CREATE INDEX idx_scan_subtasks_status
    ON scan_subtasks(scan_id, status);
```

## 8. AI Workspace and Embeddings

```sql
-- AI conversations with project context
CREATE TABLE ai_conversations (
    id BIGSERIAL PRIMARY KEY,
    project_id BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(255),
    context_data JSONB DEFAULT '{}'::jsonb,
    message_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ai_conversations_project ON ai_conversations(project_id);
CREATE INDEX idx_ai_conversations_user ON ai_conversations(user_id);

-- AI messages
CREATE TABLE ai_messages (
    id BIGSERIAL PRIMARY KEY,
    conversation_id BIGINT NOT NULL REFERENCES ai_conversations(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    metadata JSONB DEFAULT '{}'::jsonb,
    credits_used INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ai_messages_conversation ON ai_messages(conversation_id, created_at);

-- Embedding chunks for RAG (pgvector)
CREATE TABLE embedding_chunks (
    id BIGSERIAL PRIMARY KEY,
    project_id BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    source_id TEXT NOT NULL, -- e.g., page:{id}, doc:{id}, conversation:{id}
    source_type TEXT NOT NULL, -- 'page', 'document', 'conversation', 'scan_result'
    chunk_id UUID NOT NULL DEFAULT gen_random_uuid(),
    
    -- Content
    content TEXT NOT NULL,
    content_tsv tsvector, -- Full-text search
    embedding vector(768), -- text-embedding-004 default dimension
    
    -- Metadata
    metadata JSONB DEFAULT '{}'::jsonb,
    chunk_index INTEGER, -- Position within source
    
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_embedding_chunks_project ON embedding_chunks(project_id);
CREATE INDEX idx_embedding_chunks_source ON embedding_chunks(source_type, source_id);
CREATE INDEX idx_embedding_chunks_tsv ON embedding_chunks USING GIN (content_tsv);

-- Vector similarity search index (choose based on pgvector version and dataset size)
-- IVFFlat for smaller datasets (< 1M vectors)
CREATE INDEX idx_embedding_chunks_vec_ivf
    ON embedding_chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists=100);

-- HNSW for larger datasets (if available in pgvector version)
-- CREATE INDEX idx_embedding_chunks_vec_hnsw
--     ON embedding_chunks USING hnsw (embedding vector_cosine_ops) WITH (m=16, ef_construction=64);
```

## 9. Development Data Seeding

```sql
-- Insert default credit packs
INSERT INTO credit_packs (sku, name, description, credits, price_cents, sort_order) VALUES
('starter', 'Starter Pack', 'Perfect for getting started', 100, 99, 1),
('professional', 'Professional Pack', 'For regular users', 500, 399, 2),
('business', 'Business Pack', 'For heavy usage', 1000, 699, 3),
('enterprise', 'Enterprise Pack', 'Maximum value', 2500, 1499, 4);

-- Development mode: Create dev user and grant credits (only in dev environment)
-- This would be handled by the development setup script
```

## 10. Performance Optimization Functions

```sql
-- Function to clean up expired reservations
CREATE OR REPLACE FUNCTION cleanup_expired_reservations() RETURNS INTEGER AS $$
DECLARE
    cleaned_count INTEGER;
BEGIN
    UPDATE credit_reservations 
    SET status = 'released', released_at = CURRENT_TIMESTAMP
    WHERE status = 'active' AND expires_at < CURRENT_TIMESTAMP;
    
    GET DIAGNOSTICS cleaned_count = ROW_COUNT;
    RETURN cleaned_count;
END;
$$ LANGUAGE plpgsql;

-- Function to get user balance with reserved credits
CREATE OR REPLACE FUNCTION get_user_available_balance(p_user_id INTEGER) RETURNS INTEGER AS $$
DECLARE
    total_balance INTEGER;
    reserved_amount INTEGER;
BEGIN
    -- Get total balance from ledger
    SELECT COALESCE(SUM(change), 0) INTO total_balance
    FROM credit_ledger
    WHERE user_id = p_user_id;
    
    -- Get currently reserved credits
    SELECT COALESCE(SUM(amount), 0) INTO reserved_amount
    FROM credit_reservations
    WHERE user_id = p_user_id AND status = 'active' AND expires_at > CURRENT_TIMESTAMP;
    
    RETURN total_balance - reserved_amount;
END;
$$ LANGUAGE plpgsql;

-- Function to archive old scan results
CREATE OR REPLACE FUNCTION archive_old_scans(days_old INTEGER DEFAULT 90) RETURNS INTEGER AS $$
DECLARE
    archived_count INTEGER;
BEGIN
    -- Move old completed scans to archive table (if implemented)
    -- For now, just update status
    UPDATE scan_results 
    SET status = 'archived'
    WHERE status IN ('completed', 'failed') 
    AND completed_at < CURRENT_TIMESTAMP - INTERVAL '1 day' * days_old;
    
    GET DIAGNOSTICS archived_count = ROW_COUNT;
    RETURN archived_count;
END;
$$ LANGUAGE plpgsql;
```

## 11. Indexes for Performance

```sql
-- Additional performance indexes
CREATE INDEX CONCURRENTLY idx_credit_ledger_balance_calc ON credit_ledger (user_id, id);
CREATE INDEX CONCURRENTLY idx_external_api_payloads_cleanup ON external_api_payloads (ttl_expires_at) WHERE ttl_expires_at < CURRENT_TIMESTAMP;
CREATE INDEX CONCURRENTLY idx_scan_results_active ON scan_results (project_id, status) WHERE status NOT IN ('completed', 'failed', 'canceled');
CREATE INDEX CONCURRENTLY idx_page_assets_recent ON page_assets (project_id, created_at DESC);

-- Partial indexes for common queries
CREATE INDEX CONCURRENTLY idx_users_unverified ON users (id) WHERE is_verified = FALSE;
CREATE INDEX CONCURRENTLY idx_projects_active ON projects (user_id, id) WHERE status = 'active';
```

This improved database architecture incorporates the sophisticated patterns from the old documentation including:

1. **Single-flight job processing** to prevent duplicate API calls
2. **Append-only credit ledger** for audit trails and consistency
3. **Credit reservations** for atomic operations
4. **Advanced caching** with TTL and license enforcement
5. **State machine orchestration** for scan processing
6. **Vector embeddings** for AI/RAG capabilities
7. **Performance optimizations** with proper indexing strategies

The schema is designed for Docker-first development with proper constraints, indexes, and functions for optimal performance.
