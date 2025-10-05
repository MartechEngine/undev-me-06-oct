# System Integrations

## Overview
External API integrations and system connections implementation aligned with sitemap.md specifications.

## 1. Backend Structure (backend/app/integrations/)

### 1.1 Google Cloud Services Integration
```python
# backend/app/integrations/google_cloud.py
from google.cloud import storage, aiplatform
from google.oauth2 import service_account
import os

class GoogleCloudService:
    def __init__(self):
        credentials_path = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
        self.credentials = service_account.Credentials.from_service_account_file(credentials_path)
        self.storage_client = storage.Client(credentials=self.credentials)
        self.bucket_name = os.getenv('GCS_BUCKET_NAME')
        
    async def upload_file(self, file_data: bytes, file_name: str, content_type: str = None):
        """Upload file to Google Cloud Storage"""
        
        bucket = self.storage_client.bucket(self.bucket_name)
        blob = bucket.blob(file_name)
        
        if content_type:
            blob.content_type = content_type
            
        blob.upload_from_string(file_data)
        
        # Make file publicly accessible
        blob.make_public()
        
        return blob.public_url
    
    async def delete_file(self, file_name: str):
        """Delete file from Google Cloud Storage"""
        
        bucket = self.storage_client.bucket(self.bucket_name)
        blob = bucket.blob(file_name)
        blob.delete()
        
    async def generate_signed_url(self, file_name: str, expiration_hours: int = 1):
        """Generate signed URL for private file access"""
        
        bucket = self.storage_client.bucket(self.bucket_name)
        blob = bucket.blob(file_name)
        
        url = blob.generate_signed_url(
            expiration=datetime.utcnow() + timedelta(hours=expiration_hours),
            method='GET'
        )
        
        return url
```

### 1.2 Razorpay Payment Integration
```python
# backend/app/integrations/razorpay_service.py
import razorpay
import hmac
import hashlib
import os

class RazorpayService:
    def __init__(self):
        self.client = razorpay.Client(
            auth=(os.getenv('RAZORPAY_KEY_ID'), os.getenv('RAZORPAY_KEY_SECRET'))
        )
    
    async def create_order(self, amount: float, currency: str = 'INR', receipt: str = None):
        """Create Razorpay order"""
        
        order_data = {
            'amount': int(amount * 100),  # Amount in paise
            'currency': currency,
            'receipt': receipt or f'order_{int(datetime.utcnow().timestamp())}',
            'payment_capture': 1
        }
        
        order = self.client.order.create(data=order_data)
        return order
    
    async def verify_payment_signature(self, order_id: str, payment_id: str, signature: str):
        """Verify payment signature"""
        
        key_secret = os.getenv('RAZORPAY_KEY_SECRET')
        
        # Create signature
        message = f"{order_id}|{payment_id}"
        expected_signature = hmac.new(
            key_secret.encode(),
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(expected_signature, signature)
    
    async def get_payment_details(self, payment_id: str):
        """Get payment details"""
        
        payment = self.client.payment.fetch(payment_id)
        return payment
    
    async def create_refund(self, payment_id: str, amount: float = None):
        """Create refund"""
        
        refund_data = {}
        if amount:
            refund_data['amount'] = int(amount * 100)
            
        refund = self.client.payment.refund(payment_id, refund_data)
        return refund
```

### 1.3 SERP API Integration
```python
# backend/app/integrations/serp_api.py
import aiohttp
import os

class SERPApiService:
    def __init__(self):
        self.api_key = os.getenv('SERP_API_KEY')
        self.base_url = 'https://serpapi.com/search'
    
    async def search_google(self, query: str, location: str = 'United States', 
                           num_results: int = 10, device: str = 'desktop'):
        """Search Google SERP"""
        
        params = {
            'engine': 'google',
            'q': query,
            'location': location,
            'num': num_results,
            'device': device,
            'api_key': self.api_key
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(self.base_url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._parse_google_results(data)
                else:
                    raise Exception(f"SERP API error: {response.status}")
    
    async def get_keyword_suggestions(self, seed_keyword: str, location: str = 'United States'):
        """Get keyword suggestions"""
        
        params = {
            'engine': 'google_autocomplete',
            'q': seed_keyword,
            'location': location,
            'api_key': self.api_key
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(self.base_url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('suggestions', [])
                else:
                    raise Exception(f"SERP API error: {response.status}")
    
    async def track_keyword_rankings(self, domain: str, keywords: list, location: str = 'United States'):
        """Track keyword rankings for domain"""
        
        rankings = {}
        
        for keyword in keywords:
            params = {
                'engine': 'google',
                'q': keyword,
                'location': location,
                'num': 100,
                'api_key': self.api_key
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(self.base_url, params=params) as response:
                    if response.status == 200:
                        data = await response.json()
                        position = self._find_domain_position(data, domain)
                        rankings[keyword] = position
                    else:
                        rankings[keyword] = None
        
        return rankings
    
    def _parse_google_results(self, data: dict):
        """Parse Google SERP results"""
        
        results = {
            'organic_results': [],
            'ads': [],
            'featured_snippet': None,
            'knowledge_graph': None,
            'local_results': []
        }
        
        # Organic results
        if 'organic_results' in data:
            for result in data['organic_results']:
                results['organic_results'].append({
                    'position': result.get('position'),
                    'title': result.get('title'),
                    'link': result.get('link'),
                    'snippet': result.get('snippet'),
                    'displayed_link': result.get('displayed_link')
                })
        
        # Ads
        if 'ads' in data:
            for ad in data['ads']:
                results['ads'].append({
                    'position': ad.get('position'),
                    'title': ad.get('title'),
                    'link': ad.get('link'),
                    'snippet': ad.get('snippet')
                })
        
        # Featured snippet
        if 'answer_box' in data:
            results['featured_snippet'] = {
                'title': data['answer_box'].get('title'),
                'snippet': data['answer_box'].get('snippet'),
                'link': data['answer_box'].get('link')
            }
        
        return results
    
    def _find_domain_position(self, serp_data: dict, domain: str):
        """Find domain position in SERP results"""
        
        if 'organic_results' not in serp_data:
            return None
            
        for result in serp_data['organic_results']:
            if domain in result.get('link', ''):
                return result.get('position')
        
        return None
```

### 1.4 Email Service Integration
```python
# backend/app/integrations/email_service.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import os

class EmailService:
    def __init__(self):
        self.smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        self.smtp_port = int(os.getenv('SMTP_PORT', '587'))
        self.username = os.getenv('SMTP_USERNAME')
        self.password = os.getenv('SMTP_PASSWORD')
        self.from_email = os.getenv('FROM_EMAIL')
    
    async def send_email(self, to_email: str, subject: str, body: str, 
                        is_html: bool = False, attachments: list = None):
        """Send email"""
        
        msg = MIMEMultipart()
        msg['From'] = self.from_email
        msg['To'] = to_email
        msg['Subject'] = subject
        
        # Add body
        if is_html:
            msg.attach(MIMEText(body, 'html'))
        else:
            msg.attach(MIMEText(body, 'plain'))
        
        # Add attachments
        if attachments:
            for attachment in attachments:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(attachment['data'])
                encoders.encode_base64(part)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename= {attachment["filename"]}'
                )
                msg.attach(part)
        
        # Send email
        try:
            server = smtplib.SMTP(self.smtp_server, self.smtp_port)
            server.starttls()
            server.login(self.username, self.password)
            text = msg.as_string()
            server.sendmail(self.from_email, to_email, text)
            server.quit()
            return True
        except Exception as e:
            print(f"Email sending failed: {str(e)}")
            return False
    
    async def send_verification_email(self, to_email: str, verification_token: str):
        """Send email verification"""
        
        verification_url = f"{os.getenv('FRONTEND_URL')}/verify-email?token={verification_token}"
        
        subject = "Verify Your Email - Martech Engine"
        body = f"""
        <html>
        <body>
            <h2>Welcome to Martech Engine!</h2>
            <p>Please click the link below to verify your email address:</p>
            <p><a href="{verification_url}" style="background-color: #4CAF50; color: white; padding: 14px 20px; text-decoration: none; border-radius: 4px;">Verify Email</a></p>
            <p>If the button doesn't work, copy and paste this link into your browser:</p>
            <p>{verification_url}</p>
            <p>This link will expire in 24 hours.</p>
        </body>
        </html>
        """
        
        return await self.send_email(to_email, subject, body, is_html=True)
    
    async def send_password_reset_email(self, to_email: str, reset_token: str):
        """Send password reset email"""
        
        reset_url = f"{os.getenv('FRONTEND_URL')}/reset-password?token={reset_token}"
        
        subject = "Password Reset - Martech Engine"
        body = f"""
        <html>
        <body>
            <h2>Password Reset Request</h2>
            <p>You requested a password reset for your Martech Engine account.</p>
            <p>Click the link below to reset your password:</p>
            <p><a href="{reset_url}" style="background-color: #f44336; color: white; padding: 14px 20px; text-decoration: none; border-radius: 4px;">Reset Password</a></p>
            <p>If the button doesn't work, copy and paste this link into your browser:</p>
            <p>{reset_url}</p>
            <p>This link will expire in 1 hour.</p>
            <p>If you didn't request this reset, please ignore this email.</p>
        </body>
        </html>
        """
        
        return await self.send_email(to_email, subject, body, is_html=True)
```

## 2. Integration Configuration (backend/app/core/config.py)

### 2.1 Environment Configuration
```python
# backend/app/core/config.py
from pydantic import BaseSettings
import os

class Settings(BaseSettings):
    # Database
    DATABASE_URL: str = os.getenv('DATABASE_URL')
    
    # JWT
    SECRET_KEY: str = os.getenv('SECRET_KEY')
    ALGORITHM: str = 'HS256'
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Google Cloud
    GOOGLE_APPLICATION_CREDENTIALS: str = os.getenv('GOOGLE_APPLICATION_CREDENTIALS')
    GCS_BUCKET_NAME: str = os.getenv('GCS_BUCKET_NAME')
    VERTEX_AI_PROJECT_ID: str = os.getenv('VERTEX_AI_PROJECT_ID')
    VERTEX_AI_LOCATION: str = os.getenv('VERTEX_AI_LOCATION', 'us-central1')
    
    # Razorpay
    RAZORPAY_KEY_ID: str = os.getenv('RAZORPAY_KEY_ID')
    RAZORPAY_KEY_SECRET: str = os.getenv('RAZORPAY_KEY_SECRET')
    
    # SERP API
    SERP_API_KEY: str = os.getenv('SERP_API_KEY')
    
    # Email
    SMTP_SERVER: str = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
    SMTP_PORT: int = int(os.getenv('SMTP_PORT', '587'))
    SMTP_USERNAME: str = os.getenv('SMTP_USERNAME')
    SMTP_PASSWORD: str = os.getenv('SMTP_PASSWORD')
    FROM_EMAIL: str = os.getenv('FROM_EMAIL')
    
    # Frontend
    FRONTEND_URL: str = os.getenv('FRONTEND_URL', 'http://localhost:3000')
    
    # Redis (for caching)
    REDIS_URL: str = os.getenv('REDIS_URL', 'redis://localhost:6379')
    
    # Rate limiting
    RATE_LIMIT_PER_MINUTE: int = int(os.getenv('RATE_LIMIT_PER_MINUTE', '60'))
    
    class Config:
        env_file = '.env'

settings = Settings()
```

## 3. Frontend Integration Components

### 3.1 Payment Integration Component
```typescript
// frontend/src/components/payments/RazorpayCheckout.tsx
import { useEffect } from 'react';

interface RazorpayCheckoutProps {
  amount: number;
  currency: string;
  orderId: string;
  onSuccess: (response: any) => void;
  onError: (error: any) => void;
}

export const RazorpayCheckout: React.FC<RazorpayCheckoutProps> = ({
  amount,
  currency,
  orderId,
  onSuccess,
  onError
}) => {
  useEffect(() => {
    // Load Razorpay script
    const script = document.createElement('script');
    script.src = 'https://checkout.razorpay.com/v1/checkout.js';
    script.async = true;
    document.body.appendChild(script);
    
    return () => {
      document.body.removeChild(script);
    };
  }, []);
  
  const handlePayment = () => {
    const options = {
      key: process.env.REACT_APP_RAZORPAY_KEY_ID,
      amount: amount * 100, // Amount in paise
      currency: currency,
      name: 'Martech Engine',
      description: 'Credit Purchase',
      order_id: orderId,
      handler: function (response: any) {
        // Verify payment on backend
        verifyPayment(response).then(onSuccess).catch(onError);
      },
      prefill: {
        name: 'User Name',
        email: 'user@example.com'
      },
      theme: {
        color: '#3399cc'
      }
    };
    
    const rzp = new (window as any).Razorpay(options);
    rzp.open();
  };
  
  const verifyPayment = async (response: any) => {
    const verifyResponse = await fetch('/api/v1/payments/verify', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        order_id: response.razorpay_order_id,
        payment_id: response.razorpay_payment_id,
        signature: response.razorpay_signature
      })
    });
    
    if (!verifyResponse.ok) {
      throw new Error('Payment verification failed');
    }
    
    return await verifyResponse.json();
  };
  
  return (
    <button onClick={handlePayment} className="razorpay-checkout-btn">
      Pay ₹{amount}
    </button>
  );
};
```

### 3.2 File Upload Component
```typescript
// frontend/src/components/common/FileUpload.tsx
import { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';

interface FileUploadProps {
  onUpload: (files: File[]) => void;
  acceptedTypes?: string[];
  maxFiles?: number;
  maxSize?: number;
}

export const FileUpload: React.FC<FileUploadProps> = ({
  onUpload,
  acceptedTypes = ['image/*', 'application/pdf'],
  maxFiles = 5,
  maxSize = 10 * 1024 * 1024 // 10MB
}) => {
  const [uploading, setUploading] = useState(false);
  const [uploadedFiles, setUploadedFiles] = useState<string[]>([]);
  
  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    setUploading(true);
    
    try {
      const uploadPromises = acceptedFiles.map(async (file) => {
        const formData = new FormData();
        formData.append('file', file);
        
        const response = await fetch('/api/v1/files/upload', {
          method: 'POST',
          body: formData
        });
        
        if (response.ok) {
          const data = await response.json();
          return data.file_url;
        } else {
          throw new Error(`Upload failed for ${file.name}`);
        }
      });
      
      const uploadedUrls = await Promise.all(uploadPromises);
      setUploadedFiles(prev => [...prev, ...uploadedUrls]);
      onUpload(acceptedFiles);
      
    } catch (error) {
      console.error('Upload failed:', error);
    } finally {
      setUploading(false);
    }
  }, [onUpload]);
  
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: acceptedTypes.reduce((acc, type) => ({ ...acc, [type]: [] }), {}),
    maxFiles,
    maxSize
  });
  
  return (
    <div className="file-upload">
      <div 
        {...getRootProps()} 
        className={`dropzone ${isDragActive ? 'active' : ''} ${uploading ? 'uploading' : ''}`}
      >
        <input {...getInputProps()} />
        
        {uploading ? (
          <div className="upload-progress">
            <div className="spinner"></div>
            <p>Uploading files...</p>
          </div>
        ) : isDragActive ? (
          <p>Drop the files here...</p>
        ) : (
          <div className="upload-prompt">
            <p>Drag & drop files here, or click to select</p>
            <p className="upload-limits">
              Max {maxFiles} files, {Math.round(maxSize / 1024 / 1024)}MB each
            </p>
          </div>
        )}
      </div>
      
      {uploadedFiles.length > 0 && (
        <div className="uploaded-files">
          <h4>Uploaded Files:</h4>
          <ul>
            {uploadedFiles.map((url, index) => (
              <li key={index}>
                <a href={url} target="_blank" rel="noopener noreferrer">
                  {url.split('/').pop()}
                </a>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
};
```

## 4. Integration Service Layer

### 4.1 Integration Manager
```python
# backend/app/services/integration_manager.py
from app.integrations.google_cloud import GoogleCloudService
from app.integrations.razorpay_service import RazorpayService
from app.integrations.serp_api import SERPApiService
from app.integrations.email_service import EmailService

class IntegrationManager:
    def __init__(self):
        self.google_cloud = GoogleCloudService()
        self.razorpay = RazorpayService()
        self.serp_api = SERPApiService()
        self.email_service = EmailService()
    
    async def health_check(self):
        """Check health of all integrations"""
        
        health_status = {
            'google_cloud': await self._check_google_cloud(),
            'razorpay': await self._check_razorpay(),
            'serp_api': await self._check_serp_api(),
            'email_service': await self._check_email_service()
        }
        
        return health_status
    
    async def _check_google_cloud(self):
        """Check Google Cloud connectivity"""
        try:
            # Test bucket access
            bucket = self.google_cloud.storage_client.bucket(self.google_cloud.bucket_name)
            bucket.exists()
            return {'status': 'healthy', 'message': 'Connected'}
        except Exception as e:
            return {'status': 'unhealthy', 'message': str(e)}
    
    async def _check_razorpay(self):
        """Check Razorpay connectivity"""
        try:
            # Test API access
            orders = self.razorpay.client.order.all({'count': 1})
            return {'status': 'healthy', 'message': 'Connected'}
        except Exception as e:
            return {'status': 'unhealthy', 'message': str(e)}
    
    async def _check_serp_api(self):
        """Check SERP API connectivity"""
        try:
            # Test API with simple query
            await self.serp_api.search_google('test', num_results=1)
            return {'status': 'healthy', 'message': 'Connected'}
        except Exception as e:
            return {'status': 'unhealthy', 'message': str(e)}
    
    async def _check_email_service(self):
        """Check email service connectivity"""
        try:
            # Test SMTP connection
            server = smtplib.SMTP(self.email_service.smtp_server, self.email_service.smtp_port)
            server.starttls()
            server.login(self.email_service.username, self.email_service.password)
            server.quit()
            return {'status': 'healthy', 'message': 'Connected'}
        except Exception as e:
            return {'status': 'unhealthy', 'message': str(e)}
```

## Next Steps
Proceed to **16_DEPLOYMENT_AND_CONFIGURATION.md** for deployment setup, environment configuration, and production readiness implementation.
