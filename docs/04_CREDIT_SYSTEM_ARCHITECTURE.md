# Credit System Architecture

## Overview
Complete credit management system with billing, reservations, and real-time updates aligned with sitemap.md specifications.

## 1. Credit Economy Model

### 1.1 Credit Pricing Structure
```python
CREDIT_PACKS = {
    "pack_10": {"price_inr": 10.00, "credits": 100, "bonus": 0},
    "pack_50": {"price_inr": 50.00, "credits": 500, "bonus": 50},
    "pack_100": {"price_inr": 100.00, "credits": 1000, "bonus": 200},
    "pack_500": {"price_inr": 500.00, "credits": 5000, "bonus": 1500}
}

WELCOME_CREDITS = 500  # Awarded upon email verification
```

### 1.2 Credit Service Implementation
```python
class CreditService:
    def __init__(self, db, redis):
        self.db = db
        self.redis = redis
    
    async def get_credit_balance(self, user_id: int) -> Dict[str, float]:
        account = await self.db.fetch_one("""
            SELECT total_credits, available_credits, reserved_credits
            FROM credit_accounts WHERE user_id = $1
        """, user_id)
        
        return {
            "total": float(account['total_credits']),
            "available": float(account['available_credits']),
            "reserved": float(account['reserved_credits'])
        }
    
    async def add_credits(self, user_id: int, amount: float, transaction_type: str, reference_id: str = None):
        async with self.db.transaction():
            # Update account
            account = await self.db.fetch_one("""
                UPDATE credit_accounts 
                SET total_credits = total_credits + $1,
                    available_credits = available_credits + $1,
                    updated_at = NOW()
                WHERE user_id = $2
                RETURNING id, total_credits
            """, amount, user_id)
            
            # Record transaction
            await self.db.execute("""
                INSERT INTO credit_transactions 
                (account_id, transaction_type, amount, balance_after, reference_id)
                VALUES ($1, $2, $3, $4, $5)
            """, account['id'], transaction_type, amount, account['total_credits'], reference_id)
            
            # Notify via SSE
            await self.notify_credit_update(user_id)
    
    async def reserve_credits(self, user_id: int, amount: float, operation_type: str) -> str:
        reservation_id = f"res_{user_id}_{int(time.time())}_{secrets.token_hex(8)}"
        
        async with self.db.transaction():
            # Check available credits
            account = await self.db.fetch_one("""
                SELECT id, available_credits FROM credit_accounts WHERE user_id = $1
            """, user_id)
            
            if account['available_credits'] < amount:
                raise InsufficientCreditsError("Not enough credits available")
            
            # Create reservation
            expires_at = datetime.utcnow() + timedelta(hours=1)
            await self.db.execute("""
                INSERT INTO credit_reservations 
                (reservation_id, user_id, operation_type, estimated_credits, status, expires_at)
                VALUES ($1, $2, $3, $4, 'reserved', $5)
            """, reservation_id, user_id, operation_type, amount, expires_at)
            
            # Update account
            await self.db.execute("""
                UPDATE credit_accounts 
                SET available_credits = available_credits - $1,
                    reserved_credits = reserved_credits + $1
                WHERE user_id = $2
            """, amount, user_id)
        
        return reservation_id
```

## 2. Razorpay Integration

### 2.1 Order Creation API
```python
import razorpay

razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET))

@app.post("/api/v1/billing/create-order")
async def create_credit_order(
    pack_type: str,
    current_user: User = Depends(get_current_user)
):
    if pack_type not in CREDIT_PACKS:
        raise HTTPException(status_code=400, detail="Invalid pack type")
    
    pack = CREDIT_PACKS[pack_type]
    order_id = f"order_{current_user.id}_{int(time.time())}"
    
    # Create Razorpay order
    razorpay_order = razorpay_client.order.create({
        "amount": int(pack["price_inr"] * 100),  # Amount in paise
        "currency": "INR",
        "receipt": order_id,
        "notes": {
            "user_id": str(current_user.id),
            "pack_type": pack_type
        }
    })
    
    # Store order in database
    await db.execute("""
        INSERT INTO credit_orders 
        (user_id, order_id, razorpay_order_id, amount_inr, credit_amount, pack_type, status)
        VALUES ($1, $2, $3, $4, $5, $6, 'created')
    """, current_user.id, order_id, razorpay_order['id'], 
        pack["price_inr"], pack["credits"] + pack["bonus"], pack_type)
    
    return {
        "order_id": razorpay_order['id'],
        "amount": razorpay_order['amount'],
        "currency": razorpay_order['currency'],
        "key": RAZORPAY_KEY_ID
    }

@app.post("/api/v1/billing/verify-payment")
async def verify_payment(
    razorpay_order_id: str,
    razorpay_payment_id: str,
    razorpay_signature: str,
    current_user: User = Depends(get_current_user)
):
    # Verify signature
    params_dict = {
        'razorpay_order_id': razorpay_order_id,
        'razorpay_payment_id': razorpay_payment_id,
        'razorpay_signature': razorpay_signature
    }
    
    try:
        razorpay_client.utility.verify_payment_signature(params_dict)
    except:
        raise HTTPException(status_code=400, detail="Invalid payment signature")
    
    # Update order status
    order = await db.fetch_one("""
        UPDATE credit_orders 
        SET status = 'paid', razorpay_payment_id = $1, paid_at = NOW()
        WHERE razorpay_order_id = $2 AND user_id = $3
        RETURNING credit_amount
    """, razorpay_payment_id, razorpay_order_id, current_user.id)
    
    # Add credits to account
    await credit_service.add_credits(
        current_user.id, 
        order['credit_amount'], 
        'purchase', 
        razorpay_payment_id
    )
    
    return {"success": True, "credits_added": order['credit_amount']}
```

## 3. Frontend Credit Components

### 3.1 Credit Balance Display
```typescript
const CreditBalance: React.FC = () => {
    const [credits, setCredits] = useState({ available: 0, reserved: 0, total: 0 });
    const [showTopUp, setShowTopUp] = useState(false);
    
    useEffect(() => {
        loadCredits();
        setupSSE();
    }, []);
    
    const loadCredits = async () => {
        const response = await fetch('/api/v1/billing/balance');
        const data = await response.json();
        setCredits(data);
    };
    
    const setupSSE = () => {
        const eventSource = new EventSource('/api/v1/billing/balance/stream');
        eventSource.onmessage = (event) => {
            const data = JSON.parse(event.data);
            setCredits(data);
        };
        return () => eventSource.close();
    };
    
    return (
        <div className="credit-balance">
            <div className="balance-display">
                <span className="label">Credits:</span>
                <span className="amount">{credits.available.toLocaleString()}</span>
                {credits.reserved > 0 && (
                    <span className="reserved">({credits.reserved} reserved)</span>
                )}
            </div>
            
            <button onClick={() => setShowTopUp(true)} className="top-up-btn">
                Top Up Credits
            </button>
            
            {showTopUp && (
                <CreditTopUpModal onClose={() => setShowTopUp(false)} />
            )}
        </div>
    );
};
```

### 3.2 Credit Purchase Modal
```typescript
const CreditTopUpModal: React.FC<{ onClose: () => void }> = ({ onClose }) => {
    const [selectedPack, setSelectedPack] = useState('pack_50');
    const [isProcessing, setIsProcessing] = useState(false);
    
    const packs = [
        { id: 'pack_10', price: 10, credits: 100, bonus: 0 },
        { id: 'pack_50', price: 50, credits: 500, bonus: 50 },
        { id: 'pack_100', price: 100, credits: 1000, bonus: 200 },
        { id: 'pack_500', price: 500, credits: 5000, bonus: 1500 }
    ];
    
    const handlePurchase = async () => {
        setIsProcessing(true);
        
        try {
            // Create order
            const orderResponse = await fetch('/api/v1/billing/create-order', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ pack_type: selectedPack })
            });
            const orderData = await orderResponse.json();
            
            // Initialize Razorpay
            const options = {
                key: orderData.key,
                amount: orderData.amount,
                currency: orderData.currency,
                order_id: orderData.order_id,
                name: "Martech Engine",
                description: "Credit Top-up",
                handler: async (response: any) => {
                    await verifyPayment(response);
                },
                theme: { color: "#3B82F6" }
            };
            
            const rzp = new (window as any).Razorpay(options);
            rzp.open();
        } catch (error) {
            console.error('Payment failed:', error);
        } finally {
            setIsProcessing(false);
        }
    };
    
    const verifyPayment = async (response: any) => {
        const verifyResponse = await fetch('/api/v1/billing/verify-payment', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(response)
        });
        
        if (verifyResponse.ok) {
            onClose();
            // Credits will update via SSE
        }
    };
    
    return (
        <Modal onClose={onClose}>
            <div className="credit-topup-modal">
                <h3>Top Up Credits</h3>
                
                <div className="pack-selection">
                    {packs.map(pack => (
                        <div 
                            key={pack.id}
                            className={`pack-option ${selectedPack === pack.id ? 'selected' : ''}`}
                            onClick={() => setSelectedPack(pack.id)}
                        >
                            <div className="pack-price">₹{pack.price}</div>
                            <div className="pack-credits">
                                {pack.credits.toLocaleString()} credits
                                {pack.bonus > 0 && (
                                    <span className="bonus">+{pack.bonus} bonus</span>
                                )}
                            </div>
                        </div>
                    ))}
                </div>
                
                <button 
                    onClick={handlePurchase}
                    disabled={isProcessing}
                    className="purchase-btn"
                >
                    {isProcessing ? 'Processing...' : 'Purchase Credits'}
                </button>
            </div>
        </Modal>
    );
};
```

## Next Steps
Proceed to **04_PROJECT_MANAGEMENT_SYSTEM.md** for project creation and domain validation implementation.
