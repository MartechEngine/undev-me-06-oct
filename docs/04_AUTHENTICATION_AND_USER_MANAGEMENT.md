# 04. Authentication and User Management

## Overview
Complete authentication system with email verification, password management, and user state management aligned with sitemap.md specifications.

### Dev Mode Toggles and Welcome Credits
- `DEV_MODE=true` enables developer conveniences (mock services, hot reload).
- `SKIP_EMAIL_VERIFICATION=true` allows login without verifying email (dev only).
- `AUTO_VERIFY_USERS=true` auto-sets `is_verified` on registration (dev only).
- Welcome credits are granted idempotently after verification; duplicate grants are prevented via a uniqueness constraint in the credit ledger (see database doc).
For migration safety when introducing or changing uniqueness constraints, follow the guidance in `docs/03_DATABASE_MIGRATIONS_PLAYBOOK.md`.
Treat welcome-credit grant retries as safe: if a unique-violation occurs, handle it as a successful no-op and proceed.

### Failed Login Counters and Temporary Lockout
- Increment a per-user failed login counter on invalid credentials.
- Apply exponential backoff via short-lived lockout windows (e.g., 1m, 5m, 15m) after thresholds.
- Reset counters on successful login; allow admin override/unlock.
- Persist audit logs for attempts and lockouts; avoid leaking which field failed.
- Surface a generic error during lockout; do not disclose lockout status in detail.

## 1. User Registration Flow
Note: The post-verification welcome credit grant is safe to retry; treat unique-violation as a successful no-op and continue the flow.

### 1.1 Registration API
```python
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, EmailStr
import bcrypt
import secrets
from datetime import datetime, timedelta

class UserRegistrationRequest(BaseModel):
    email: EmailStr
    password: str
    name: str

@app.post("/api/v1/auth/register")
async def register_user(request: UserRegistrationRequest):
    # Check if user already exists
    existing_user = await db.fetch_one(
        "SELECT id FROM users WHERE email = $1", request.email
    )
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Hash password
    password_hash = bcrypt.hashpw(request.password.encode('utf-8'), bcrypt.gensalt())
    
    # Create user
    user = await db.fetch_one("""
        INSERT INTO users (email, password_hash, name, verification_state)
        VALUES ($1, $2, $3, 'unverified')
        RETURNING id, email, name, verification_state, created_at
    """, request.email, password_hash.decode('utf-8'), request.name)
    
    # Create credit account
    await db.execute("""
        INSERT INTO credit_accounts (user_id, total_credits, available_credits)
        VALUES ($1, 0, 0)
    """, user['id'])
    
    # Generate verification token
    token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(hours=24)
    
    await db.execute("""
        INSERT INTO email_verification_tokens (user_id, token, expires_at)
        VALUES ($1, $2, $3)
    """, user['id'], token, expires_at)
    
    # Send verification email
    await email_service.send_verification_email(request.email, token)
    
    # Update user state
    await db.execute("""
        UPDATE users SET verification_state = 'pending_verification', 
                        verification_sent_at = NOW()
        WHERE id = $1
    """, user['id'])
    
    return {
        "user": user,
        "message": "Registration successful. Please check your email for verification."
    }
```

### 1.2 Registration Frontend Component
```typescript
interface RegistrationFormProps {
    onRegistrationSuccess: (user: User) => void;
}

const RegistrationForm: React.FC<RegistrationFormProps> = ({ onRegistrationSuccess }) => {
    const [formData, setFormData] = useState({
        email: '',
        password: '',
        confirmPassword: '',
        name: ''
    });
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [errors, setErrors] = useState<Record<string, string>>({});
    
    const validateForm = () => {
        const newErrors: Record<string, string> = {};
        
        if (!formData.email) newErrors.email = 'Email is required';
        if (!formData.password) newErrors.password = 'Password is required';
        if (formData.password.length < 8) newErrors.password = 'Password must be at least 8 characters';
        if (formData.password !== formData.confirmPassword) {
            newErrors.confirmPassword = 'Passwords do not match';
        }
        if (!formData.name) newErrors.name = 'Name is required';
        
        setErrors(newErrors);
        return Object.keys(newErrors).length === 0;
    };
    
    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!validateForm()) return;
        
        setIsSubmitting(true);
        try {
            const response = await fetch('/api/v1/auth/register', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    email: formData.email,
                    password: formData.password,
                    name: formData.name
                })
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail);
            }
            
            const data = await response.json();
            onRegistrationSuccess(data.user);
        } catch (error) {
            setErrors({ general: error.message });
        } finally {
            setIsSubmitting(false);
        }
    };
    
    return (
        <form onSubmit={handleSubmit} className="registration-form">
            <h2>Create Your Account</h2>
            
            {errors.general && (
                <div className="error-banner">
                    <AlertCircleIcon />
                    {errors.general}
                </div>
            )}
            
            <div className="form-group">
                <label htmlFor="name">Full Name</label>
                <input
                    id="name"
                    type="text"
                    value={formData.name}
                    onChange={(e) => setFormData({...formData, name: e.target.value})}
                    className={errors.name ? 'error' : ''}
                />
                {errors.name && <span className="error-text">{errors.name}</span>}
            </div>
            
            <div className="form-group">
                <label htmlFor="email">Email Address</label>
                <input
                    id="email"
                    type="email"
                    value={formData.email}
                    onChange={(e) => setFormData({...formData, email: e.target.value})}
                    className={errors.email ? 'error' : ''}
                />
                {errors.email && <span className="error-text">{errors.email}</span>}
            </div>
            
            <div className="form-group">
                <label htmlFor="password">Password</label>
                <input
                    id="password"
                    type="password"
                    value={formData.password}
                    onChange={(e) => setFormData({...formData, password: e.target.value})}
                    className={errors.password ? 'error' : ''}
                />
                {errors.password && <span className="error-text">{errors.password}</span>}
            </div>
            
            <div className="form-group">
                <label htmlFor="confirmPassword">Confirm Password</label>
                <input
                    id="confirmPassword"
                    type="password"
                    value={formData.confirmPassword}
                    onChange={(e) => setFormData({...formData, confirmPassword: e.target.value})}
                    className={errors.confirmPassword ? 'error' : ''}
                />
                {errors.confirmPassword && <span className="error-text">{errors.confirmPassword}</span>}
            </div>
            
            <button type="submit" disabled={isSubmitting}>
                {isSubmitting ? 'Creating Account...' : 'Create Account'}
            </button>
            
            <p className="login-link">
                Already have an account? <a href="/login">Sign in</a>
            </p>
        </form>
    );
};
```

## 2. Email Verification System

### 2.1 Email Verification API
```python
@app.post("/api/v1/auth/verify-email/{token}")
async def verify_email(token: str):
    # Find valid token
    token_record = await db.fetch_one("""
        SELECT vt.user_id, vt.expires_at, u.email, u.verification_state
        FROM email_verification_tokens vt
        JOIN users u ON vt.user_id = u.id
        WHERE vt.token = $1 AND vt.used = FALSE
    """, token)
    
    if not token_record:
        raise HTTPException(status_code=400, detail="Invalid verification token")
    
    if token_record['expires_at'] < datetime.utcnow():
        # Mark token as expired
        await db.execute(
            "UPDATE users SET verification_state = 'verification_expired' WHERE id = $1",
            token_record['user_id']
        )
        raise HTTPException(status_code=400, detail="Verification token has expired")
    
    # Mark token as used
    await db.execute(
        "UPDATE email_verification_tokens SET used = TRUE WHERE token = $1", token
    )
    
    # Verify user
    await db.execute("""
        UPDATE users SET 
            verification_state = 'verified',
            verified_at = NOW()
        WHERE id = $1
    """, token_record['user_id'])
    
    # Award welcome credits
    await credit_service.add_welcome_credits(token_record['user_id'])
    
    # Send welcome email
    await email_service.send_welcome_email(token_record['email'])
    
    return {"success": True, "message": "Email verified successfully"}

@app.post("/api/v1/auth/resend-verification")
async def resend_verification(current_user: User = Depends(get_current_user)):
    if current_user.verification_state == 'verified':
        raise HTTPException(status_code=400, detail="Email already verified")
    
    # Check rate limit
    if current_user.last_verification_sent:
        time_diff = datetime.utcnow() - current_user.last_verification_sent
        if time_diff.total_seconds() < 300:  # 5 minutes
            raise HTTPException(
                status_code=429, 
                detail=f"Please wait {300 - int(time_diff.total_seconds())} seconds before requesting again"
            )
    
    # Generate new token
    token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(hours=24)
    
    await db.execute("""
        INSERT INTO email_verification_tokens (user_id, token, expires_at)
        VALUES ($1, $2, $3)
    """, current_user.id, token, expires_at)
    
    # Send email
    await email_service.send_verification_email(current_user.email, token)
    
    # Update timestamp
    await db.execute("""
        UPDATE users SET 
            verification_state = 'pending_verification',
            last_verification_sent = NOW()
        WHERE id = $1
    """, current_user.id)
    
    return {"success": True, "message": "Verification email sent"}
```

### 2.2 Email Verification Frontend
```typescript
const EmailVerificationPage: React.FC = () => {
    const { token } = useParams<{ token: string }>();
    const [verificationStatus, setVerificationStatus] = useState<'verifying' | 'success' | 'error'>('verifying');
    const [message, setMessage] = useState('');
    
    useEffect(() => {
        verifyEmail();
    }, [token]);
    
    const verifyEmail = async () => {
        try {
            const response = await fetch(`/api/v1/auth/verify-email/${token}`, {
                method: 'POST'
            });
            
            if (response.ok) {
                setVerificationStatus('success');
                setMessage('Email verified successfully! You can now access all features.');
                // Redirect to dashboard after 3 seconds
                setTimeout(() => {
                    window.location.href = '/dashboard';
                }, 3000);
            } else {
                const error = await response.json();
                setVerificationStatus('error');
                setMessage(error.detail);
            }
        } catch (error) {
            setVerificationStatus('error');
            setMessage('Verification failed. Please try again.');
        }
    };
    
    return (
        <div className="verification-page">
            <div className="verification-card">
                {verificationStatus === 'verifying' && (
                    <>
                        <LoadingSpinner size={48} />
                        <h2>Verifying your email...</h2>
                        <p>Please wait while we verify your email address.</p>
                    </>
                )}
                
                {verificationStatus === 'success' && (
                    <>
                        <CheckCircleIcon size={48} className="text-green-500" />
                        <h2>Email Verified!</h2>
                        <p>{message}</p>
                        <div className="success-actions">
                            <p className="credits-awarded">
                                🎉 You've been awarded 500 welcome credits!
                            </p>
                            <button onClick={() => window.location.href = '/dashboard'}>
                                Go to Dashboard
                            </button>
                        </div>
                    </>
                )}
                
                {verificationStatus === 'error' && (
                    <>
                        <XCircleIcon size={48} className="text-red-500" />
                        <h2>Verification Failed</h2>
                        <p>{message}</p>
                        <div className="error-actions">
                            <button onClick={() => window.location.href = '/resend-verification'}>
                                Request New Verification Email
                            </button>
                            <button onClick={() => window.location.href = '/login'}>
                                Back to Login
                            </button>
                        </div>
                    </>
                )}
            </div>
        </div>
    );
};
```

## 3. Login System

### 3.1 Login API
```python
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from datetime import timedelta

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

@app.post("/api/v1/auth/login")
async def login(request: LoginRequest):
    # Find user
    user = await db.fetch_one("""
        SELECT id, email, password_hash, name, verification_state, last_login_at
        FROM users WHERE email = $1
    """, request.email)
    
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Verify password
    if not bcrypt.checkpw(request.password.encode('utf-8'), user['password_hash'].encode('utf-8')):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Update last login
    await db.execute(
        "UPDATE users SET last_login_at = NOW() WHERE id = $1", user['id']
    )
    
    # Generate JWT token
    token_data = {
        "user_id": user['id'],
        "email": user['email'],
        "exp": datetime.utcnow() + timedelta(days=7)
    }
    token = jwt.encode(token_data, JWT_SECRET, algorithm="HS256")
    
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user['id'],
            "email": user['email'],
            "name": user['name'],
            "verification_state": user['verification_state']
        }
    }

# JWT Authentication dependency
security = HTTPBearer()

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=["HS256"])
        user_id = payload.get("user_id")
        
        user = await db.fetch_one("""
            SELECT id, email, name, verification_state, created_at
            FROM users WHERE id = $1
        """, user_id)
        
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
```

### 3.2 Login Frontend Component
```typescript
const LoginForm: React.FC = () => {
    const [formData, setFormData] = useState({ email: '', password: '' });
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [error, setError] = useState('');
    
    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setIsSubmitting(true);
        setError('');
        
        try {
            const response = await fetch('/api/v1/auth/login', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(formData)
            });
            
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail);
            }
            
            const data = await response.json();
            
            // Store token
            localStorage.setItem('access_token', data.access_token);
            
            // Redirect based on verification status
            if (data.user.verification_state === 'verified') {
                window.location.href = '/dashboard';
            } else {
                window.location.href = '/verify-email';
            }
        } catch (error) {
            setError(error.message);
        } finally {
            setIsSubmitting(false);
        }
    };
    
    return (
        <form onSubmit={handleSubmit} className="login-form">
            <h2>Sign In</h2>
            
            {error && (
                <div className="error-banner">
                    <AlertCircleIcon />
                    {error}
                </div>
            )}
            
            <div className="form-group">
                <label htmlFor="email">Email Address</label>
                <input
                    id="email"
                    type="email"
                    value={formData.email}
                    onChange={(e) => setFormData({...formData, email: e.target.value})}
                    required
                />
            </div>
            
            <div className="form-group">
                <label htmlFor="password">Password</label>
                <input
                    id="password"
                    type="password"
                    value={formData.password}
                    onChange={(e) => setFormData({...formData, password: e.target.value})}
                    required
                />
            </div>
            
            <button type="submit" disabled={isSubmitting}>
                {isSubmitting ? 'Signing In...' : 'Sign In'}
            </button>
            
            <div className="form-links">
                <a href="/forgot-password">Forgot Password?</a>
                <a href="/register">Create Account</a>
            </div>
        </form>
    );
};
```

## 4. Password Reset System

### 4.1 Password Reset API
```python
class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

@app.post("/api/v1/auth/forgot-password")
async def forgot_password(request: ForgotPasswordRequest):
    # Find user
    user = await db.fetch_one(
        "SELECT id, email FROM users WHERE email = $1", request.email
    )
    
    if not user:
        # Don't reveal if email exists
        return {"success": True, "message": "If the email exists, a reset link has been sent"}
    
    # Generate reset token
    token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(hours=1)
    
    await db.execute("""
        INSERT INTO password_reset_tokens (user_id, token, expires_at)
        VALUES ($1, $2, $3)
    """, user['id'], token, expires_at)
    
    # Send reset email
    await email_service.send_password_reset_email(user['email'], token)
    
    return {"success": True, "message": "Password reset email sent"}

@app.post("/api/v1/auth/reset-password")
async def reset_password(request: ResetPasswordRequest):
    # Find valid token
    token_record = await db.fetch_one("""
        SELECT rt.user_id, rt.expires_at
        FROM password_reset_tokens rt
        WHERE rt.token = $1 AND rt.used = FALSE
    """, request.token)
    
    if not token_record:
        raise HTTPException(status_code=400, detail="Invalid reset token")
    
    if token_record['expires_at'] < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Reset token has expired")
    
    # Hash new password
    password_hash = bcrypt.hashpw(request.new_password.encode('utf-8'), bcrypt.gensalt())
    
    # Update password
    await db.execute("""
        UPDATE users SET password_hash = $1, updated_at = NOW()
        WHERE id = $2
    """, password_hash.decode('utf-8'), token_record['user_id'])
    
    # Mark token as used
    await db.execute(
        "UPDATE password_reset_tokens SET used = TRUE WHERE token = $1", request.token
    )
    
    return {"success": True, "message": "Password reset successfully"}
```

## 5. User Profile Management

### 5.1 Profile API
```python
class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = None
    avatar_url: Optional[str] = None

@app.get("/api/v1/auth/profile")
async def get_profile(current_user: User = Depends(get_current_user)):
    # Get credit balance
    credit_account = await db.fetch_one("""
        SELECT total_credits, available_credits, reserved_credits
        FROM credit_accounts WHERE user_id = $1
    """, current_user.id)
    
    return {
        "user": current_user,
        "credits": credit_account
    }

@app.put("/api/v1/auth/profile")
async def update_profile(
    request: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user)
):
    update_fields = []
    params = []
    param_count = 0
    
    if request.name is not None:
        param_count += 1
        update_fields.append(f"name = ${param_count}")
        params.append(request.name)
    
    if request.avatar_url is not None:
        param_count += 1
        update_fields.append(f"avatar_url = ${param_count}")
        params.append(request.avatar_url)
    
    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields to update")
    
    param_count += 1
    params.append(current_user.id)
    
    query = f"""
        UPDATE users SET {', '.join(update_fields)}, updated_at = NOW()
        WHERE id = ${param_count}
        RETURNING id, email, name, avatar_url, verification_state
    """
    
    updated_user = await db.fetch_one(query, *params)
    return {"user": updated_user}
```

## 6. Authentication Context

### 6.1 Auth Context Provider
```typescript
interface AuthContextType {
    user: User | null;
    isAuthenticated: boolean;
    isVerified: boolean;
    login: (email: string, password: string) => Promise<void>;
    logout: () => void;
    refreshUser: () => Promise<void>;
}

const AuthContext = createContext<AuthContextType | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
    const [user, setUser] = useState<User | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    
    useEffect(() => {
        checkAuthStatus();
    }, []);
    
    const checkAuthStatus = async () => {
        const token = localStorage.getItem('access_token');
        if (!token) {
            setIsLoading(false);
            return;
        }
        
        try {
            const response = await fetch('/api/v1/auth/profile', {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            
            if (response.ok) {
                const data = await response.json();
                setUser(data.user);
            } else {
                localStorage.removeItem('access_token');
            }
        } catch (error) {
            localStorage.removeItem('access_token');
        } finally {
            setIsLoading(false);
        }
    };
    
    const login = async (email: string, password: string) => {
        const response = await fetch('/api/v1/auth/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ email, password })
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail);
        }
        
        const data = await response.json();
        localStorage.setItem('access_token', data.access_token);
        setUser(data.user);
    };
    
    const logout = () => {
        localStorage.removeItem('access_token');
        setUser(null);
        window.location.href = '/login';
    };
    
    const refreshUser = async () => {
        await checkAuthStatus();
    };
    
    const value = {
        user,
        isAuthenticated: !!user,
        isVerified: user?.verification_state === 'verified',
        login,
        logout,
        refreshUser
    };
    
    if (isLoading) {
        return <LoadingScreen />;
    }
    
    return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = () => {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within AuthProvider');
    }
    return context;
};
```

## 7. Protected Routes

### 7.1 Route Protection Component
```typescript
interface ProtectedRouteProps {
    children: React.ReactNode;
    requireVerification?: boolean;
}

const ProtectedRoute: React.FC<ProtectedRouteProps> = ({ 
    children, 
    requireVerification = true 
}) => {
    const { isAuthenticated, isVerified, user } = useAuth();
    
    if (!isAuthenticated) {
        return <Navigate to="/login" replace />;
    }
    
    if (requireVerification && !isVerified) {
        return <Navigate to="/verify-email" replace />;
    }
    
    return <>{children}</>;
};

// Usage in routing
const AppRoutes = () => {
    return (
        <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/register" element={<RegisterPage />} />
            <Route path="/verify-email" element={<EmailVerificationPage />} />
            <Route path="/verify-email/:token" element={<EmailVerificationPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password/:token" element={<ResetPasswordPage />} />
            
            <Route path="/dashboard" element={
                <ProtectedRoute>
                    <Dashboard />
                </ProtectedRoute>
            } />
            
            <Route path="/projects" element={
                <ProtectedRoute>
                    <ProjectsPage />
                </ProtectedRoute>
            } />
            
            {/* Other protected routes */}
        </Routes>
    );
};
```

## Next Steps
Proceed to **03_CREDIT_SYSTEM_ARCHITECTURE.md** for complete credit management system implementation.
