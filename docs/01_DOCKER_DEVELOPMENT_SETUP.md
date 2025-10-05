# Development Setup and Docker Configuration

## Overview
Docker-first development environment setup with dev mode configuration that defers real email verification, third-party APIs, and CI/CD for end-phase implementation.

## 1. Project Structure

```
martech-engine-app/
├── .gitignore
├── .pre-commit-config.yaml
├── docker-compose.yml
├── docker-compose.dev.yml
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── Dockerfile.dev
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── alembic.ini
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── __init__.py
│   │   │   ├── config.py
│   │   │   ├── security.py
│   │   │   └── database.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── v1/
│   │   │       ├── __init__.py
│   │   │       └── routers/
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── models/
│   │   │   ├── schemas/
│   │   │   └── migrations/
│   │   └── services/
│   └── tests/
├── frontend/
│   ├── Dockerfile
│   ├── Dockerfile.dev
│   ├── package.json
│   ├── src/
│   └── public/
└── docs/
```

## 2. Docker Configuration

### 2.1 Development Docker Compose (docker-compose.dev.yml)

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: martech_engine_dev
      POSTGRES_USER: dev_user
      POSTGRES_PASSWORD: dev_password
    ports:
      - "5432:5432"
    volumes:
      - postgres_dev_data:/var/lib/postgresql/data
      - ./backend/db/init.sql:/docker-entrypoint-initdb.d/init.sql
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U dev_user -d martech_engine_dev"]
      interval: 10s
      timeout: 5s
      retries: 5

  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"
    volumes:
      - redis_dev_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 5s
      retries: 3

  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile.dev
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
      - /app/__pycache__
    environment:
      - ENVIRONMENT=development
      - DATABASE_URL=postgresql://dev_user:dev_password@postgres:5432/martech_engine_dev
      - REDIS_URL=redis://redis:6379
      - SECRET_KEY=dev-secret-key-change-in-production
      - FRONTEND_URL=http://localhost:3000
      # Dev mode flags
      - DEV_MODE=true
      - SKIP_EMAIL_VERIFICATION=true
      - USE_MOCK_APIS=true
      - AUTO_VERIFY_USERS=true
      - PYTHONUNBUFFERED=1
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.dev
    ports:
      - "3000:3000"
    volumes:
      - ./frontend:/app
      - /app/node_modules
    environment:
      - REACT_APP_API_URL=http://localhost:8000
      - REACT_APP_ENV=development
      - REACT_APP_DEV_MODE=true
      - CHOKIDAR_USEPOLLING=true
    depends_on:
      - backend
    command: npm start

  mailhog:
    image: mailhog/mailhog:latest
    ports:
      - "1025:1025"  # SMTP
      - "8025:8025"  # Web UI
    environment:
      - MH_STORAGE=maildir
      - MH_MAILDIR_PATH=/maildir
    volumes:
      - mailhog_data:/maildir

volumes:
  postgres_dev_data:
  redis_dev_data:
  mailhog_data:
```

### 2.2 Backend Development Dockerfile (backend/Dockerfile.dev)

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies including curl for health checks
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements-dev.txt .
RUN pip install --no-cache-dir -r requirements-dev.txt

# Copy application code
COPY . .

# Create non-root user
RUN useradd --create-home --shell /bin/bash app \
    && chown -R app:app /app
USER app

# Expose port
EXPOSE 8000

# Development command (overridden in docker-compose)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

### 2.3 Frontend Development Dockerfile (frontend/Dockerfile.dev)

```dockerfile
FROM node:18-alpine

WORKDIR /app

# Copy package files
COPY package*.json ./

# Install dependencies
RUN npm ci

# Copy source code
COPY . .

# Create non-root user
RUN addgroup -g 1001 -S nodejs
RUN adduser -S nextjs -u 1001
RUN chown -R nextjs:nodejs /app
USER nextjs

# Expose port
EXPOSE 3000

# Development command
CMD ["npm", "start"]
```

## 3. Development Configuration

### 3.1 Backend Development Config (backend/app/core/config.py)

```python
from pydantic import BaseSettings
import os
from typing import Optional

class Settings(BaseSettings):
    # Environment
    ENVIRONMENT: str = os.getenv('ENVIRONMENT', 'development')
    DEV_MODE: bool = os.getenv('DEV_MODE', 'false').lower() == 'true'
    
    # Database
    DATABASE_URL: str = os.getenv('DATABASE_URL', 'postgresql://dev_user:dev_password@localhost:5432/martech_engine_dev')
    
    # Redis
    REDIS_URL: str = os.getenv('REDIS_URL', 'redis://localhost:6379')
    
    # JWT
    SECRET_KEY: str = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Frontend
    FRONTEND_URL: str = os.getenv('FRONTEND_URL', 'http://localhost:3000')
    
    # Development Mode Settings
    SKIP_EMAIL_VERIFICATION: bool = os.getenv('SKIP_EMAIL_VERIFICATION', 'false').lower() == 'true'
    USE_MOCK_APIS: bool = os.getenv('USE_MOCK_APIS', 'false').lower() == 'true'
    AUTO_VERIFY_USERS: bool = os.getenv('AUTO_VERIFY_USERS', 'false').lower() == 'true'
    
    # Email (Development - MailHog)
    SMTP_SERVER: str = os.getenv('SMTP_SERVER', 'mailhog' if DEV_MODE else 'smtp.gmail.com')
    SMTP_PORT: int = int(os.getenv('SMTP_PORT', '1025' if DEV_MODE else '587'))
    SMTP_USERNAME: str = os.getenv('SMTP_USERNAME', '')
    SMTP_PASSWORD: str = os.getenv('SMTP_PASSWORD', '')
    FROM_EMAIL: str = os.getenv('FROM_EMAIL', 'dev@martechengine.local')
    
    # Third-party APIs (Mock in dev mode)
    GOOGLE_APPLICATION_CREDENTIALS: Optional[str] = None if DEV_MODE else os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    RAZORPAY_KEY_ID: str = os.getenv('RAZORPAY_KEY_ID', 'mock_key_id' if DEV_MODE else '')
    RAZORPAY_KEY_SECRET: str = os.getenv('RAZORPAY_KEY_SECRET', 'mock_key_secret' if DEV_MODE else '')
    SERP_API_KEY: str = os.getenv('SERP_API_KEY', 'mock_serp_key' if DEV_MODE else '')
    
    # Logging
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'DEBUG' if DEV_MODE else 'INFO')
    
    class Config:
        env_file = '.env'

settings = Settings()
```

### 3.2 Mock Services for Development (backend/app/services/mock_services.py)

```python
from typing import Dict, Any, List
import asyncio
import json
from datetime import datetime
import random

class MockEmailService:
    """Mock email service for development"""
    
    async def send_email(self, to_email: str, subject: str, body: str, is_html: bool = False):
        print(f"📧 MOCK EMAIL SERVICE")
        print(f"To: {to_email}")
        print(f"Subject: {subject}")
        print(f"Body: {body[:100]}...")
        print(f"HTML: {is_html}")
        print("=" * 50)
        return True
    
    async def send_verification_email(self, to_email: str, verification_token: str):
        verification_url = f"http://localhost:3000/verify-email?token={verification_token}"
        
        print(f"📧 VERIFICATION EMAIL")
        print(f"To: {to_email}")
        print(f"Verification URL: {verification_url}")
        print("=" * 50)
        return True

class MockPaymentService:
    """Mock Razorpay service for development"""
    
    async def create_order(self, amount: float, currency: str = 'INR', receipt: str = None):
        mock_order = {
            'id': f'order_mock_{random.randint(1000, 9999)}',
            'amount': int(amount * 100),
            'currency': currency,
            'receipt': receipt or f'receipt_{int(datetime.utcnow().timestamp())}',
            'status': 'created',
            'created_at': int(datetime.utcnow().timestamp())
        }
        
        print(f"💳 MOCK PAYMENT ORDER CREATED")
        print(f"Order: {json.dumps(mock_order, indent=2)}")
        print("=" * 50)
        
        return mock_order
    
    async def verify_payment_signature(self, order_id: str, payment_id: str, signature: str):
        print(f"✅ MOCK PAYMENT VERIFICATION")
        print(f"Order ID: {order_id}")
        print(f"Payment ID: {payment_id}")
        print(f"Signature: {signature}")
        print("Result: VERIFIED (mock)")
        print("=" * 50)
        return True

class MockSERPService:
    """Mock SERP API service for development"""
    
    async def search_google(self, query: str, location: str = 'United States', num_results: int = 10):
        await asyncio.sleep(0.5)  # Simulate API delay
        
        mock_results = {
            'organic_results': [
                {
                    'position': i + 1,
                    'title': f'Mock Result {i + 1} for "{query}"',
                    'link': f'https://example{i + 1}.com',
                    'snippet': f'This is a mock search result snippet for {query}...',
                    'displayed_link': f'example{i + 1}.com'
                }
                for i in range(min(num_results, 5))
            ],
            'ads': [
                {
                    'position': 1,
                    'title': f'Mock Ad for "{query}"',
                    'link': 'https://mockad.com',
                    'snippet': 'This is a mock advertisement result.'
                }
            ],
            'featured_snippet': {
                'title': f'Featured Snippet for "{query}"',
                'snippet': f'Mock featured snippet content for {query}...',
                'link': 'https://mockfeatured.com'
            }
        }
        
        print(f"🔍 MOCK SERP SEARCH")
        print(f"Query: {query}")
        print(f"Location: {location}")
        print(f"Results: {len(mock_results['organic_results'])} organic results")
        print("=" * 50)
        
        return mock_results
    
    async def get_keyword_suggestions(self, seed_keyword: str, location: str = 'United States'):
        await asyncio.sleep(0.3)
        
        mock_suggestions = [
            f'{seed_keyword} tips',
            f'{seed_keyword} guide',
            f'{seed_keyword} tutorial',
            f'best {seed_keyword}',
            f'{seed_keyword} 2024'
        ]
        
        print(f"💡 MOCK KEYWORD SUGGESTIONS")
        print(f"Seed: {seed_keyword}")
        print(f"Suggestions: {mock_suggestions}")
        print("=" * 50)
        
        return mock_suggestions

class MockAIService:
    """Mock AI service for development"""
    
    async def generate_content(self, prompt: str, content_type: str = 'blog'):
        await asyncio.sleep(1)  # Simulate AI processing time
        
        mock_content = f"""
        # Mock {content_type.title()} Content
        
        This is mock content generated for the prompt: "{prompt[:50]}..."
        
        ## Introduction
        This is a mock introduction paragraph that would normally be generated by AI.
        
        ## Main Content
        Here's the main content section with relevant information about the topic.
        
        ## Conclusion
        This concludes our mock AI-generated content.
        
        *Generated by Mock AI Service*
        """
        
        print(f"🤖 MOCK AI CONTENT GENERATION")
        print(f"Prompt: {prompt[:100]}...")
        print(f"Type: {content_type}")
        print(f"Length: {len(mock_content)} characters")
        print("=" * 50)
        
        return mock_content.strip()
    
    async def analyze_content(self, content: str):
        await asyncio.sleep(0.5)
        
        mock_analysis = {
            'word_count': len(content.split()),
            'readability_score': random.randint(60, 90),
            'seo_score': random.randint(70, 95),
            'sentiment': random.choice(['positive', 'neutral', 'negative']),
            'key_topics': ['mock topic 1', 'mock topic 2', 'mock topic 3'],
            'suggestions': [
                'Add more relevant keywords',
                'Improve readability',
                'Include more examples'
            ]
        }
        
        print(f"📊 MOCK CONTENT ANALYSIS")
        print(f"Content length: {len(content)} characters")
        print(f"Analysis: {json.dumps(mock_analysis, indent=2)}")
        print("=" * 50)
        
        return mock_analysis
```

### 3.3 Development Service Factory (backend/app/core/service_factory.py)

```python
from app.core.config import settings
from app.services.mock_services import (
    MockEmailService,
    MockPaymentService, 
    MockSERPService,
    MockAIService
)

def get_email_service():
    if settings.DEV_MODE and settings.USE_MOCK_APIS:
        return MockEmailService()
    else:
        from app.integrations.email_service import EmailService
        return EmailService()

def get_payment_service():
    if settings.DEV_MODE and settings.USE_MOCK_APIS:
        return MockPaymentService()
    else:
        from app.integrations.razorpay_service import RazorpayService
        return RazorpayService()

def get_serp_service():
    if settings.DEV_MODE and settings.USE_MOCK_APIS:
        return MockSERPService()
    else:
        from app.integrations.serp_api import SERPApiService
        return SERPApiService()

def get_ai_service():
    if settings.DEV_MODE and settings.USE_MOCK_APIS:
        return MockAIService()
    else:
        from app.services.ai_service import AIService
        return AIService()
```

## 4. Development Scripts

### 4.1 Development Setup Script (scripts/dev-setup.sh)

```bash
#!/bin/bash

echo "🚀 Setting up Martech Engine Development Environment"

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "✅ .env file created. Please review and update as needed."
fi

# Build and start development environment
echo "🏗️  Building development containers..."
docker-compose -f docker-compose.dev.yml build

echo "🚀 Starting development environment..."
docker-compose -f docker-compose.dev.yml up -d

# Wait for services to be healthy
echo "⏳ Waiting for services to be ready..."
sleep 10

# Run database migrations
echo "🗄️  Running database migrations..."
docker-compose -f docker-compose.dev.yml exec backend alembic upgrade head

# Create initial dev user
echo "👤 Creating initial development user..."
docker-compose -f docker-compose.dev.yml exec backend python -c "
from app.db.database import get_db
from app.services.user_service import UserService
from app.core.service_factory import get_email_service

db = next(get_db())
user_service = UserService(db, get_email_service())

try:
    user = user_service.create_user(
        email='dev@example.com',
        password='devpassword123',
        full_name='Dev User'
    )
    if user:
        # Auto-verify in dev mode
        user.is_verified = True
        db.commit()
        print('✅ Dev user created: dev@example.com / devpassword123')
    else:
        print('ℹ️  Dev user already exists')
except Exception as e:
    print(f'ℹ️  Dev user setup: {e}')
"

echo ""
echo "🎉 Development environment is ready!"
echo ""
echo "📍 Services:"
echo "   • Backend API: http://localhost:8000"
echo "   • Frontend App: http://localhost:3000"
echo "   • MailHog (Email): http://localhost:8025"
echo "   • PostgreSQL: localhost:5432"
echo "   • Redis: localhost:6379"
echo ""
echo "👤 Development User:"
echo "   • Email: dev@example.com"
echo "   • Password: devpassword123"
echo ""
echo "🛠️  Useful Commands:"
echo "   • View logs: docker-compose -f docker-compose.dev.yml logs -f"
echo "   • Stop services: docker-compose -f docker-compose.dev.yml down"
echo "   • Rebuild: docker-compose -f docker-compose.dev.yml up --build"
```

### 4.2 Quick Start Commands (Makefile)

```makefile
.PHONY: dev-up dev-down dev-logs dev-shell-backend dev-shell-frontend dev-reset

# Development environment
dev-up:
	@echo "🚀 Starting development environment..."
	docker-compose -f docker-compose.dev.yml up -d
	@echo "✅ Development environment started"

dev-down:
	@echo "🛑 Stopping development environment..."
	docker-compose -f docker-compose.dev.yml down
	@echo "✅ Development environment stopped"

dev-logs:
	docker-compose -f docker-compose.dev.yml logs -f

dev-shell-backend:
	docker-compose -f docker-compose.dev.yml exec backend bash

dev-shell-frontend:
	docker-compose -f docker-compose.dev.yml exec frontend sh

dev-reset:
	@echo "🔄 Resetting development environment..."
	docker-compose -f docker-compose.dev.yml down -v
	docker-compose -f docker-compose.dev.yml up --build -d
	@echo "✅ Development environment reset"

# Database operations
db-migrate:
	docker-compose -f docker-compose.dev.yml exec backend alembic upgrade head

db-rollback:
	docker-compose -f docker-compose.dev.yml exec backend alembic downgrade -1

db-shell:
	docker-compose -f docker-compose.dev.yml exec postgres psql -U dev_user -d martech_engine_dev

# Testing
test-backend:
	docker-compose -f docker-compose.dev.yml exec backend pytest tests/ -v

test-frontend:
	docker-compose -f docker-compose.dev.yml exec frontend npm test

# Code quality
lint-backend:
	docker-compose -f docker-compose.dev.yml exec backend ruff check app/
	docker-compose -f docker-compose.dev.yml exec backend black --check app/

format-backend:
	docker-compose -f docker-compose.dev.yml exec backend black app/
	docker-compose -f docker-compose.dev.yml exec backend ruff --fix app/
```

## 5. Development Features

### 5.1 Auto-User Verification
- In dev mode, users are automatically verified upon registration
- Email verification links still work but are optional
- Welcome credits are granted immediately

### 5.2 Mock API Services
- All third-party APIs (Google Cloud, Razorpay, SERP) are mocked
- Mock services provide realistic responses with console logging
- Easy to switch between mock and real services via environment variables

### 5.3 Email Testing with MailHog
- All emails are captured by MailHog instead of being sent
- Web interface at http://localhost:8025 to view emails
- Perfect for testing email verification flows

### 5.4 Hot Reloading
- Backend: Uvicorn with `--reload` flag
- Frontend: React development server with hot module replacement
- Database changes via Alembic migrations

### 5.5 Development Data
- Pre-seeded with development user account
- Sample projects and data for testing
- Easy database reset via `make dev-reset`

### 5.6 Dev SSE Echo Validation
- Validate frontend SSE consumption without running scans
- Start backend in dev mode (already streams mock echo when enabled)
- Test via curl:
   ```bash
   curl -N http://localhost:8000/api/v1/dev/sse/echo
   ```
- Open in browser to verify event flow and reconnection behavior

## 6. Getting Started

1. **Clone and Setup:**
   ```bash
   git clone <repository>
   cd martech-engine-app
   chmod +x scripts/dev-setup.sh
   ./scripts/dev-setup.sh
   ```

2. **Start Development:**
   ```bash
   make dev-up
   ```

3. **Access Services:**
   - Frontend: http://localhost:3000
   - Backend API: http://localhost:8000
   - API Docs: http://localhost:8000/docs
   - MailHog: http://localhost:8025

4. **Login with Dev Account:**
   - Email: dev@example.com
   - Password: devpassword123

This setup provides a complete Docker-first development environment with all the benefits of containerization while maintaining the flexibility and speed needed for active development.
