# Settings and Preferences

## Overview
User settings, preferences, and account management implementation aligned with sitemap.md specifications.

## 1. Backend Structure (backend/app/api/v1/routers/settings.py)

### 1.1 Settings Router Implementation
```python
from fastapi import APIRouter, Depends, HTTPException
from app.services.settings_service import SettingsService
from app.db.schemas.settings import UserPreferences, NotificationSettings, SecuritySettings

router = APIRouter(prefix="/settings", tags=["settings"])

@router.get("/preferences")
async def get_user_preferences(
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends()
):
    preferences = await settings_service.get_user_preferences(current_user.id)
    return {"preferences": preferences}

@router.put("/preferences")
async def update_user_preferences(
    preferences: UserPreferences,
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends()
):
    updated_preferences = await settings_service.update_user_preferences(
        current_user.id, preferences
    )
    return {"preferences": updated_preferences}

@router.get("/notifications")
async def get_notification_settings(
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends()
):
    notifications = await settings_service.get_notification_settings(current_user.id)
    return {"notifications": notifications}

@router.put("/notifications")
async def update_notification_settings(
    notifications: NotificationSettings,
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends()
):
    updated_notifications = await settings_service.update_notification_settings(
        current_user.id, notifications
    )
    return {"notifications": updated_notifications}

@router.get("/security")
async def get_security_settings(
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends()
):
    security = await settings_service.get_security_settings(current_user.id)
    return {"security": security}

@router.put("/security")
async def update_security_settings(
    security: SecuritySettings,
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends()
):
    updated_security = await settings_service.update_security_settings(
        current_user.id, security
    )
    return {"security": updated_security}

@router.post("/change-password")
async def change_password(
    password_data: dict,
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends()
):
    success = await settings_service.change_password(
        current_user.id, 
        password_data["current_password"],
        password_data["new_password"]
    )
    
    if not success:
        raise HTTPException(status_code=400, detail="Invalid current password")
    
    return {"message": "Password updated successfully"}

@router.delete("/account")
async def delete_account(
    confirmation: dict,
    current_user = Depends(get_current_user),
    settings_service: SettingsService = Depends()
):
    if confirmation.get("confirm_deletion") != "DELETE":
        raise HTTPException(status_code=400, detail="Invalid confirmation")
    
    await settings_service.delete_user_account(current_user.id)
    return {"message": "Account deleted successfully"}
```

## 2. Settings Service (backend/app/services/settings_service.py)

### 2.1 Settings Management Implementation
```python
from app.db.models.user import User
from app.db.models.settings import UserPreferences, NotificationSettings, SecuritySettings
from app.core.security import verify_password, get_password_hash
from datetime import datetime

class SettingsService:
    def __init__(self, db):
        self.db = db
    
    async def get_user_preferences(self, user_id: int):
        """Get user preferences"""
        
        preferences = await self.db.query(UserPreferences).filter(
            UserPreferences.user_id == user_id
        ).first()
        
        if not preferences:
            # Create default preferences
            preferences = await self._create_default_preferences(user_id)
        
        return {
            "theme": preferences.theme,
            "language": preferences.language,
            "timezone": preferences.timezone,
            "date_format": preferences.date_format,
            "currency": preferences.currency,
            "dashboard_layout": preferences.dashboard_layout,
            "default_project_view": preferences.default_project_view,
            "auto_save_interval": preferences.auto_save_interval,
            "show_tooltips": preferences.show_tooltips,
            "compact_mode": preferences.compact_mode
        }
    
    async def update_user_preferences(self, user_id: int, preferences_data: dict):
        """Update user preferences"""
        
        preferences = await self.db.query(UserPreferences).filter(
            UserPreferences.user_id == user_id
        ).first()
        
        if not preferences:
            preferences = UserPreferences(user_id=user_id)
            self.db.add(preferences)
        
        # Update preferences
        for key, value in preferences_data.items():
            if hasattr(preferences, key):
                setattr(preferences, key, value)
        
        preferences.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(preferences)
        
        return preferences
    
    async def get_notification_settings(self, user_id: int):
        """Get notification settings"""
        
        notifications = await self.db.query(NotificationSettings).filter(
            NotificationSettings.user_id == user_id
        ).first()
        
        if not notifications:
            notifications = await self._create_default_notifications(user_id)
        
        return {
            "email_notifications": notifications.email_notifications,
            "scan_completion": notifications.scan_completion,
            "report_ready": notifications.report_ready,
            "credit_low": notifications.credit_low,
            "weekly_summary": notifications.weekly_summary,
            "marketing_updates": notifications.marketing_updates,
            "feature_announcements": notifications.feature_announcements,
            "security_alerts": notifications.security_alerts,
            "notification_frequency": notifications.notification_frequency,
            "quiet_hours_start": notifications.quiet_hours_start,
            "quiet_hours_end": notifications.quiet_hours_end
        }
    
    async def update_notification_settings(self, user_id: int, notifications_data: dict):
        """Update notification settings"""
        
        notifications = await self.db.query(NotificationSettings).filter(
            NotificationSettings.user_id == user_id
        ).first()
        
        if not notifications:
            notifications = NotificationSettings(user_id=user_id)
            self.db.add(notifications)
        
        # Update notification settings
        for key, value in notifications_data.items():
            if hasattr(notifications, key):
                setattr(notifications, key, value)
        
        notifications.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(notifications)
        
        return notifications
    
    async def get_security_settings(self, user_id: int):
        """Get security settings"""
        
        user = await self.db.query(User).filter(User.id == user_id).first()
        
        security = await self.db.query(SecuritySettings).filter(
            SecuritySettings.user_id == user_id
        ).first()
        
        if not security:
            security = await self._create_default_security(user_id)
        
        return {
            "two_factor_enabled": security.two_factor_enabled,
            "login_notifications": security.login_notifications,
            "session_timeout": security.session_timeout,
            "password_last_changed": user.password_changed_at,
            "active_sessions": await self._get_active_sessions(user_id),
            "login_history": await self._get_login_history(user_id, limit=10)
        }
    
    async def update_security_settings(self, user_id: int, security_data: dict):
        """Update security settings"""
        
        security = await self.db.query(SecuritySettings).filter(
            SecuritySettings.user_id == user_id
        ).first()
        
        if not security:
            security = SecuritySettings(user_id=user_id)
            self.db.add(security)
        
        # Update security settings
        for key, value in security_data.items():
            if hasattr(security, key):
                setattr(security, key, value)
        
        security.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(security)
        
        return security
    
    async def change_password(self, user_id: int, current_password: str, new_password: str):
        """Change user password"""
        
        user = await self.db.query(User).filter(User.id == user_id).first()
        
        # Verify current password
        if not verify_password(current_password, user.hashed_password):
            return False
        
        # Update password
        user.hashed_password = get_password_hash(new_password)
        user.password_changed_at = datetime.utcnow()
        
        await self.db.commit()
        
        # Log password change
        await self._log_security_event(user_id, "password_changed")
        
        return True
    
    async def delete_user_account(self, user_id: int):
        """Delete user account and all associated data"""
        
        # This would implement a comprehensive data deletion process
        # including projects, scans, reports, etc.
        
        # Mark user as deleted (soft delete)
        user = await self.db.query(User).filter(User.id == user_id).first()
        user.is_deleted = True
        user.deleted_at = datetime.utcnow()
        
        await self.db.commit()
        
        # Log account deletion
        await self._log_security_event(user_id, "account_deleted")
    
    async def _create_default_preferences(self, user_id: int):
        """Create default user preferences"""
        
        preferences = UserPreferences(
            user_id=user_id,
            theme="light",
            language="en",
            timezone="UTC",
            date_format="MM/DD/YYYY",
            currency="USD",
            dashboard_layout="grid",
            default_project_view="overview",
            auto_save_interval=30,
            show_tooltips=True,
            compact_mode=False
        )
        
        self.db.add(preferences)
        await self.db.commit()
        await self.db.refresh(preferences)
        
        return preferences
    
    async def _create_default_notifications(self, user_id: int):
        """Create default notification settings"""
        
        notifications = NotificationSettings(
            user_id=user_id,
            email_notifications=True,
            scan_completion=True,
            report_ready=True,
            credit_low=True,
            weekly_summary=True,
            marketing_updates=False,
            feature_announcements=True,
            security_alerts=True,
            notification_frequency="immediate",
            quiet_hours_start="22:00",
            quiet_hours_end="08:00"
        )
        
        self.db.add(notifications)
        await self.db.commit()
        await self.db.refresh(notifications)
        
        return notifications
```

## 3. Frontend Components (frontend/src/components/settings/)

### 3.1 Settings Dashboard
```typescript
export const SettingsDashboard: React.FC = () => {
  const [activeTab, setActiveTab] = useState('preferences');
  const [preferences, setPreferences] = useState(null);
  const [notifications, setNotifications] = useState(null);
  const [security, setSecurity] = useState(null);
  const [isLoading, setIsLoading] = useState(true);
  
  const tabs = [
    { id: 'preferences', label: 'Preferences', icon: '⚙️' },
    { id: 'notifications', label: 'Notifications', icon: '🔔' },
    { id: 'security', label: 'Security', icon: '🔒' },
    { id: 'account', label: 'Account', icon: '👤' }
  ];
  
  useEffect(() => {
    loadSettings();
  }, []);
  
  const loadSettings = async () => {
    setIsLoading(true);
    
    try {
      const [prefsRes, notifRes, secRes] = await Promise.all([
        fetch('/api/v1/settings/preferences'),
        fetch('/api/v1/settings/notifications'),
        fetch('/api/v1/settings/security')
      ]);
      
      const [prefsData, notifData, secData] = await Promise.all([
        prefsRes.json(),
        notifRes.json(),
        secRes.json()
      ]);
      
      setPreferences(prefsData.preferences);
      setNotifications(notifData.notifications);
      setSecurity(secData.security);
    } catch (error) {
      console.error('Failed to load settings:', error);
    } finally {
      setIsLoading(false);
    }
  };
  
  if (isLoading) {
    return <div className="settings-loading">Loading settings...</div>;
  }
  
  return (
    <div className="settings-dashboard">
      <div className="settings-header">
        <h1>Settings</h1>
        <p>Manage your account preferences and configuration</p>
      </div>
      
      <div className="settings-content">
        <div className="settings-sidebar">
          {tabs.map(tab => (
            <button
              key={tab.id}
              className={`tab-button ${activeTab === tab.id ? 'active' : ''}`}
              onClick={() => setActiveTab(tab.id)}
            >
              <span className="tab-icon">{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </div>
        
        <div className="settings-main">
          {activeTab === 'preferences' && (
            <PreferencesPanel 
              preferences={preferences} 
              onUpdate={setPreferences}
            />
          )}
          
          {activeTab === 'notifications' && (
            <NotificationsPanel 
              notifications={notifications} 
              onUpdate={setNotifications}
            />
          )}
          
          {activeTab === 'security' && (
            <SecurityPanel 
              security={security} 
              onUpdate={setSecurity}
            />
          )}
          
          {activeTab === 'account' && (
            <AccountPanel />
          )}
        </div>
      </div>
    </div>
  );
};
```

### 3.2 Preferences Panel
```typescript
interface PreferencesPanelProps {
  preferences: UserPreferences;
  onUpdate: (preferences: UserPreferences) => void;
}

export const PreferencesPanel: React.FC<PreferencesPanelProps> = ({ preferences, onUpdate }) => {
  const [localPreferences, setLocalPreferences] = useState(preferences);
  const [isSaving, setIsSaving] = useState(false);
  
  const handleSave = async () => {
    setIsSaving(true);
    
    try {
      const response = await fetch('/api/v1/settings/preferences', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(localPreferences)
      });
      
      if (response.ok) {
        const data = await response.json();
        onUpdate(data.preferences);
        // Show success message
      }
    } catch (error) {
      console.error('Failed to save preferences:', error);
    } finally {
      setIsSaving(false);
    }
  };
  
  return (
    <div className="preferences-panel">
      <div className="panel-header">
        <h2>Preferences</h2>
        <p>Customize your experience</p>
      </div>
      
      <div className="preferences-sections">
        <div className="section">
          <h3>Appearance</h3>
          
          <div className="form-group">
            <label>Theme</label>
            <select
              value={localPreferences.theme}
              onChange={(e) => setLocalPreferences({
                ...localPreferences,
                theme: e.target.value
              })}
            >
              <option value="light">Light</option>
              <option value="dark">Dark</option>
              <option value="auto">Auto</option>
            </select>
          </div>
          
          <div className="form-group">
            <label>Dashboard Layout</label>
            <select
              value={localPreferences.dashboard_layout}
              onChange={(e) => setLocalPreferences({
                ...localPreferences,
                dashboard_layout: e.target.value
              })}
            >
              <option value="grid">Grid</option>
              <option value="list">List</option>
              <option value="cards">Cards</option>
            </select>
          </div>
          
          <div className="form-group">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={localPreferences.compact_mode}
                onChange={(e) => setLocalPreferences({
                  ...localPreferences,
                  compact_mode: e.target.checked
                })}
              />
              Compact Mode
            </label>
          </div>
        </div>
        
        <div className="section">
          <h3>Localization</h3>
          
          <div className="form-group">
            <label>Language</label>
            <select
              value={localPreferences.language}
              onChange={(e) => setLocalPreferences({
                ...localPreferences,
                language: e.target.value
              })}
            >
              <option value="en">English</option>
              <option value="es">Spanish</option>
              <option value="fr">French</option>
              <option value="de">German</option>
            </select>
          </div>
          
          <div className="form-group">
            <label>Timezone</label>
            <select
              value={localPreferences.timezone}
              onChange={(e) => setLocalPreferences({
                ...localPreferences,
                timezone: e.target.value
              })}
            >
              <option value="UTC">UTC</option>
              <option value="America/New_York">Eastern Time</option>
              <option value="America/Chicago">Central Time</option>
              <option value="America/Denver">Mountain Time</option>
              <option value="America/Los_Angeles">Pacific Time</option>
            </select>
          </div>
          
          <div className="form-group">
            <label>Date Format</label>
            <select
              value={localPreferences.date_format}
              onChange={(e) => setLocalPreferences({
                ...localPreferences,
                date_format: e.target.value
              })}
            >
              <option value="MM/DD/YYYY">MM/DD/YYYY</option>
              <option value="DD/MM/YYYY">DD/MM/YYYY</option>
              <option value="YYYY-MM-DD">YYYY-MM-DD</option>
            </select>
          </div>
        </div>
        
        <div className="section">
          <h3>Workflow</h3>
          
          <div className="form-group">
            <label>Auto-save Interval (seconds)</label>
            <input
              type="number"
              min="10"
              max="300"
              value={localPreferences.auto_save_interval}
              onChange={(e) => setLocalPreferences({
                ...localPreferences,
                auto_save_interval: parseInt(e.target.value)
              })}
            />
          </div>
          
          <div className="form-group">
            <label className="checkbox-label">
              <input
                type="checkbox"
                checked={localPreferences.show_tooltips}
                onChange={(e) => setLocalPreferences({
                  ...localPreferences,
                  show_tooltips: e.target.checked
                })}
              />
              Show Tooltips
            </label>
          </div>
        </div>
      </div>
      
      <div className="panel-actions">
        <button 
          onClick={handleSave}
          disabled={isSaving}
          className="save-btn"
        >
          {isSaving ? 'Saving...' : 'Save Preferences'}
        </button>
      </div>
    </div>
  );
};
```

### 3.3 Security Panel
```typescript
interface SecurityPanelProps {
  security: SecuritySettings;
  onUpdate: (security: SecuritySettings) => void;
}

export const SecurityPanel: React.FC<SecurityPanelProps> = ({ security, onUpdate }) => {
  const [showPasswordForm, setShowPasswordForm] = useState(false);
  const [passwordForm, setPasswordForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: ''
  });
  
  const handleChangePassword = async () => {
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      alert('New passwords do not match');
      return;
    }
    
    try {
      const response = await fetch('/api/v1/settings/change-password', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          current_password: passwordForm.current_password,
          new_password: passwordForm.new_password
        })
      });
      
      if (response.ok) {
        setShowPasswordForm(false);
        setPasswordForm({ current_password: '', new_password: '', confirm_password: '' });
        // Show success message
      } else {
        // Show error message
      }
    } catch (error) {
      console.error('Failed to change password:', error);
    }
  };
  
  return (
    <div className="security-panel">
      <div className="panel-header">
        <h2>Security</h2>
        <p>Manage your account security settings</p>
      </div>
      
      <div className="security-sections">
        <div className="section">
          <h3>Password</h3>
          <div className="password-info">
            <p>Last changed: {new Date(security.password_last_changed).toLocaleDateString()}</p>
            <button 
              onClick={() => setShowPasswordForm(!showPasswordForm)}
              className="change-password-btn"
            >
              Change Password
            </button>
          </div>
          
          {showPasswordForm && (
            <div className="password-form">
              <div className="form-group">
                <label>Current Password</label>
                <input
                  type="password"
                  value={passwordForm.current_password}
                  onChange={(e) => setPasswordForm({
                    ...passwordForm,
                    current_password: e.target.value
                  })}
                />
              </div>
              
              <div className="form-group">
                <label>New Password</label>
                <input
                  type="password"
                  value={passwordForm.new_password}
                  onChange={(e) => setPasswordForm({
                    ...passwordForm,
                    new_password: e.target.value
                  })}
                />
              </div>
              
              <div className="form-group">
                <label>Confirm New Password</label>
                <input
                  type="password"
                  value={passwordForm.confirm_password}
                  onChange={(e) => setPasswordForm({
                    ...passwordForm,
                    confirm_password: e.target.value
                  })}
                />
              </div>
              
              <div className="form-actions">
                <button onClick={handleChangePassword}>Update Password</button>
                <button onClick={() => setShowPasswordForm(false)}>Cancel</button>
              </div>
            </div>
          )}
        </div>
        
        <div className="section">
          <h3>Active Sessions</h3>
          <div className="sessions-list">
            {security.active_sessions?.map(session => (
              <div key={session.id} className="session-item">
                <div className="session-info">
                  <div className="session-device">{session.device}</div>
                  <div className="session-location">{session.location}</div>
                  <div className="session-time">Last active: {session.last_active}</div>
                </div>
                <button className="revoke-session-btn">Revoke</button>
              </div>
            ))}
          </div>
        </div>
        
        <div className="section">
          <h3>Login History</h3>
          <div className="login-history">
            {security.login_history?.map((login, index) => (
              <div key={index} className="login-item">
                <div className="login-time">{new Date(login.timestamp).toLocaleString()}</div>
                <div className="login-location">{login.location}</div>
                <div className="login-device">{login.device}</div>
                <div className={`login-status ${login.success ? 'success' : 'failed'}`}>
                  {login.success ? 'Success' : 'Failed'}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
```

## Next Steps
Proceed to **15_SYSTEM_INTEGRATIONS.md** for external API integrations and system connections implementation.
