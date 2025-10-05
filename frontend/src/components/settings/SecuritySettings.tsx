import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Shield, Smartphone, Monitor, AlertTriangle, Check, X } from "lucide-react";

const SecuritySettings = () => {
  const [twoFactorEnabled, setTwoFactorEnabled] = useState(false);
  const [activeSessions] = useState([
    { 
      id: 1, 
      device: "Chrome on MacBook Pro", 
      location: "San Francisco, CA", 
      lastActive: "Active now",
      current: true 
    },
    { 
      id: 2, 
      device: "Safari on iPhone", 
      location: "San Francisco, CA", 
      lastActive: "2 hours ago",
      current: false 
    },
    { 
      id: 3, 
      device: "Chrome on Windows", 
      location: "New York, NY", 
      lastActive: "1 day ago",
      current: false 
    }
  ]);

  const terminateSession = (sessionId: number) => {
    // Handle session termination
    console.log('Terminating session:', sessionId);
  };

  return (
    <div className="space-y-6">
      {/* Authentication */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Shield size={18} className="text-primary" />
            Authentication
          </CardTitle>
          <CardDescription>
            Secure your account with advanced authentication methods
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="flex items-center justify-between p-4 rounded-lg glass-button">
            <div className="flex items-center gap-3">
              <Smartphone size={20} className="text-primary" />
              <div>
                <h4 className="font-medium">Two-Factor Authentication</h4>
                <p className="text-sm text-muted-foreground">
                  {twoFactorEnabled 
                    ? "Your account is protected with 2FA" 
                    : "Add an extra layer of security to your account"
                  }
                </p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Badge className={twoFactorEnabled ? "bg-primary/20 text-primary" : "bg-amber-500/20 text-amber-300"}>
                {twoFactorEnabled ? <Check size={12} className="mr-1" /> : <AlertTriangle size={12} className="mr-1" />}
                {twoFactorEnabled ? "Enabled" : "Disabled"}
              </Badge>
              <Button 
                variant="outline" 
                size="sm"
                className="glass-button"
                onClick={() => setTwoFactorEnabled(!twoFactorEnabled)}
              >
                {twoFactorEnabled ? "Disable" : "Enable"} 2FA
              </Button>
            </div>
          </div>

          <Separator className="bg-white/10" />

          <div className="space-y-3">
            <h4 className="font-medium">Recent Password Changes</h4>
            <div className="p-3 rounded-lg glass-button">
              <div className="flex items-center justify-between">
                <div>
                  <div className="text-sm font-medium">Password updated</div>
                  <div className="text-xs text-muted-foreground">January 15, 2024 at 2:30 PM</div>
                </div>
                <Badge variant="outline" className="bg-primary/20 text-primary">
                  <Check size={12} className="mr-1" />
                  Verified
                </Badge>
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Active Sessions */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Monitor size={18} className="text-primary" />
            Active Sessions
          </CardTitle>
          <CardDescription>
            Manage devices and locations where your account is currently signed in
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {activeSessions.map((session) => (
              <div key={session.id} className="flex items-center justify-between p-4 rounded-lg glass-button">
                <div className="flex items-center gap-3">
                  <Monitor size={20} className="text-primary" />
                  <div>
                    <div className="font-medium text-sm">{session.device}</div>
                    <div className="text-xs text-muted-foreground">{session.location}</div>
                    <div className="text-xs text-muted-foreground">{session.lastActive}</div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  {session.current ? (
                    <Badge className="bg-primary/20 text-primary">
                      Current Session
                    </Badge>
                  ) : (
                    <Button 
                      variant="outline" 
                      size="sm"
                      onClick={() => terminateSession(session.id)}
                      className="text-destructive hover:bg-destructive/10 border-destructive/50"
                    >
                      <X size={14} className="mr-1" />
                      Terminate
                    </Button>
                  )}
                </div>
              </div>
            ))}
          </div>
          
          <Button variant="outline" className="w-full mt-4 glass-button text-destructive hover:bg-destructive/10">
            <X size={16} className="mr-2" />
            Sign Out All Other Sessions
          </Button>
        </CardContent>
      </Card>

      {/* Security Recommendations */}
      <Alert className="glass-card border-primary/50">
        <Shield className="h-4 w-4 text-primary" />
        <AlertDescription className="text-primary-foreground">
          <strong>Security Tip:</strong> Enable two-factor authentication and regularly review your 
          active sessions to keep your account secure. Sign out from devices you no longer use.
        </AlertDescription>
      </Alert>
    </div>
  );
};

export default SecuritySettings;