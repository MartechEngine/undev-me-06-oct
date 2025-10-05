# Payment Gateway Architecture

## Overview
The Martech Engine supports multiple payment gateways for credit purchases with a standardized USD pricing model at $0.10 per credit.

## Supported Payment Gateways

### 1. Razorpay Integration
- **Primary Gateway**: For users in India and international markets
- **Supported Methods**: Credit/Debit Cards, UPI, Net Banking, Wallets
- **Currency**: USD (converted from local currency at checkout)
- **Webhook Support**: Real-time payment status updates
- **Test Mode**: Sandbox environment for development

### 2. PayPal Integration  
- **Secondary Gateway**: For international users and PayPal preference
- **Supported Methods**: PayPal Balance, Credit/Debit Cards, Bank Transfers
- **Currency**: USD (native support)
- **Webhook Support**: IPN (Instant Payment Notification)
- **Test Mode**: Sandbox environment for development

## Credit Pricing Model

### Base Pricing
```
1 Credit = $0.10 USD
```

### Credit Packs
| Pack ID | Credits | Bonus | Total Credits | Price (USD) | Value |
|---------|---------|-------|---------------|-------------|-------|
| pack_100 | 100 | 0 | 100 | $10.00 | Standard |
| pack_500 | 500 | 50 | 550 | $50.00 | 10% bonus |
| pack_1000 | 1000 | 200 | 1200 | $100.00 | 20% bonus |
| pack_5000 | 5000 | 1500 | 6500 | $500.00 | 30% bonus |

## Payment Flow Architecture

### 1. Payment Initiation
```mermaid
sequenceDiagram
    participant User
    participant Frontend
    participant Backend
    participant Gateway
    
    User->>Frontend: Select Credit Pack
    Frontend->>Backend: POST /api/v1/payments/create
    Backend->>Gateway: Create Payment Order
    Gateway->>Backend: Return Order ID
    Backend->>Frontend: Payment Order Details
    Frontend->>User: Redirect to Gateway
```

### 2. Payment Processing
```mermaid
sequenceDiagram
    participant User
    participant Gateway
    participant Backend
    participant Database
    
    User->>Gateway: Complete Payment
    Gateway->>Backend: Webhook Notification
    Backend->>Database: Update Payment Status
    Backend->>Database: Add Credits to User
    Backend->>User: SSE Event (Credit Update)
```

## Technical Implementation

### Environment Variables
```bash
# Razorpay Configuration
RAZORPAY_KEY_ID=rzp_test_xxxxx
RAZORPAY_KEY_SECRET=xxxxx
RAZORPAY_WEBHOOK_SECRET=xxxxx

# PayPal Configuration  
PAYPAL_CLIENT_ID=xxxxx
PAYPAL_CLIENT_SECRET=xxxxx
PAYPAL_WEBHOOK_ID=xxxxx
PAYPAL_MODE=sandbox  # or live

# Payment Configuration
PAYMENT_CURRENCY=USD
CREDIT_VALUE_USD=0.10
PAYMENT_TIMEOUT_MINUTES=15
```

### Database Schema

#### payments Table
```sql
CREATE TABLE payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id INTEGER NOT NULL REFERENCES users(id),
    credit_pack_id VARCHAR(50) NOT NULL,
    gateway VARCHAR(20) NOT NULL, -- 'razorpay' or 'paypal'
    gateway_order_id VARCHAR(255) NOT NULL,
    gateway_payment_id VARCHAR(255),
    amount_usd DECIMAL(10,2) NOT NULL,
    credits_purchased INTEGER NOT NULL,
    bonus_credits INTEGER DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'pending',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    completed_at TIMESTAMP WITH TIME ZONE,
    webhook_data JSONB,
    UNIQUE(gateway, gateway_order_id)
);

CREATE INDEX idx_payments_user_id ON payments(user_id);
CREATE INDEX idx_payments_status ON payments(status);
CREATE INDEX idx_payments_gateway_order ON payments(gateway, gateway_order_id);
```

#### payment_webhooks Table
```sql
CREATE TABLE payment_webhooks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    gateway VARCHAR(20) NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    webhook_id VARCHAR(255),
    payload JSONB NOT NULL,
    signature VARCHAR(500),
    processed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    processed_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_payment_webhooks_gateway ON payment_webhooks(gateway);
CREATE INDEX idx_payment_webhooks_processed ON payment_webhooks(processed);
```

## Security Considerations

### 1. Webhook Verification
- **Razorpay**: HMAC-SHA256 signature verification
- **PayPal**: Certificate-based verification
- **Replay Protection**: Timestamp validation and duplicate detection

### 2. Payment Data Security
- **PCI Compliance**: No card data stored locally
- **Encryption**: All sensitive data encrypted at rest
- **Audit Trail**: Complete payment history with immutable logs

### 3. Fraud Prevention
- **Rate Limiting**: Payment attempt limits per user/IP
- **Amount Validation**: Server-side price verification
- **User Verification**: Email verification required for payments

## Error Handling

### Payment Failures
```python
PAYMENT_ERROR_CODES = {
    "INSUFFICIENT_FUNDS": "Payment declined due to insufficient funds",
    "INVALID_CARD": "Invalid card details provided", 
    "GATEWAY_ERROR": "Payment gateway temporarily unavailable",
    "TIMEOUT": "Payment session expired",
    "CANCELLED": "Payment cancelled by user",
    "FRAUD_DETECTED": "Payment blocked by fraud detection"
}
```

### Retry Logic
- **Automatic Retries**: For transient gateway errors
- **Exponential Backoff**: Progressive delay between retries
- **Manual Retry**: User-initiated retry for failed payments
- **Timeout Handling**: Graceful degradation after timeout

## Monitoring & Analytics

### Payment Metrics
- **Success Rate**: Payment completion percentage by gateway
- **Average Processing Time**: Payment completion duration
- **Error Rate**: Failed payment percentage by error type
- **Revenue Tracking**: Daily/monthly revenue by gateway

### Alerting
- **High Failure Rate**: Alert when success rate drops below 95%
- **Gateway Downtime**: Monitor gateway availability
- **Webhook Delays**: Alert on webhook processing delays
- **Fraud Alerts**: Suspicious payment pattern detection

## Testing Strategy

### Development Environment
- **Mock Payments**: Simulated payment flow for development
- **Sandbox Testing**: Gateway sandbox environments
- **Webhook Testing**: Local webhook endpoint testing
- **End-to-End Testing**: Complete payment flow validation

### Test Cases
1. **Successful Payment**: Complete payment flow
2. **Failed Payment**: Various failure scenarios
3. **Webhook Processing**: Webhook handling and retries
4. **Concurrent Payments**: Multiple simultaneous payments
5. **Edge Cases**: Network failures, timeouts, duplicates

## Compliance & Regulations

### Financial Compliance
- **PCI DSS**: Payment Card Industry compliance
- **SOX**: Financial reporting accuracy
- **GDPR**: Payment data privacy protection
- **Local Regulations**: Country-specific payment laws

### Audit Requirements
- **Transaction Logs**: Immutable payment records
- **Reconciliation**: Daily payment reconciliation
- **Reporting**: Monthly financial reports
- **Data Retention**: 7-year payment data retention
