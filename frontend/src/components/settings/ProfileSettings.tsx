import React, { useEffect, useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Separator } from "@/components/ui/separator";
import { Badge } from "@/components/ui/badge";
import { User, Mail, Shield, Bell } from "lucide-react";
import { useUser, useUpdateUser } from "@/hooks/useApi";
import { useToast } from "@/components/ui/use-toast";

const ProfileSettings = () => {
  const { toast } = useToast();
  const { data: user, isLoading } = useUser();
  const updateUser = useUpdateUser();
  const [profileData, setProfileData] = useState({
    name: "",
    email: "",
    emailVerified: true,
    notifications: {
      email: true,
      push: false,
      marketing: true
    }
  });

  useEffect(() => {
    if (user) {
      setProfileData((prev) => ({
        ...prev,
        name: user.full_name || "",
        email: user.email || "",
        // emailVerified flag is a placeholder; backend may expose a separate field later
        emailVerified: true,
      }));
    }
  }, [user]);

  const onSave = async () => {
    try {
      await updateUser.mutateAsync({ full_name: profileData.name, email: profileData.email });

      toast({ title: "Profile updated", description: "Your profile details were saved." });
    } catch (e: unknown) {
      toast({ title: "Failed to save", description: e instanceof Error ? e.message : String(e), variant: "destructive" });
    }
  };

  const emailValid = React.useMemo(() => {
    if (!profileData.email) return false;
    // Basic email format check
    return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(profileData.email);
  }, [profileData.email]);
  const nameValid = profileData.name.trim().length > 0;
  const formValid = nameValid && emailValid && !isLoading;

  return (
    <div className="space-y-6">
      {/* Account Information */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <User size={18} className="text-primary" />
            Account Information
          </CardTitle>
          <CardDescription>
            Manage your personal account details and contact information
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-3">
              <div className="space-y-1.5">
                <Label htmlFor="full-name">Full Name</Label>
                <p className="text-xs text-muted-foreground">Your name as it appears across the platform</p>
              </div>
              <Input 
                id="full-name"
                value={profileData.name}
                onChange={(e) => setProfileData({...profileData, name: e.target.value})}
                className="glass-button"
                aria-label="Full name"
                aria-invalid={!nameValid}
                aria-describedby="name-error"
              />
              {!nameValid && (
                <div id="name-error" className="text-xs text-red-400 pt-1">Name is required.</div>
              )}
            </div>
            <div className="space-y-3">
              <div className="space-y-1.5">
                <Label htmlFor="email">Email Address</Label>
                <p className="text-xs text-muted-foreground">Used for account notifications and verification</p>
              </div>
              <div className="flex gap-2 items-center">
                <Input 
                  id="email"
                  value={profileData.email}
                  onChange={(e) => setProfileData({...profileData, email: e.target.value})}
                  className="glass-button"
                  aria-label="Email address"
                  aria-invalid={!emailValid}
                  aria-describedby="email-error"
                />
                <Badge className="bg-primary/20 text-primary border-primary/50">
                  <Mail size={12} className="mr-1" />
                  {profileData.emailVerified ? "Verified" : "Unverified"}
                </Badge>
              </div>
              {!emailValid && (
                <div id="email-error" className="text-xs text-red-400 pt-1">Enter a valid email address.</div>
              )}
            </div>
          </div>
          
          <div className="flex gap-3 pt-4">
            <Button className="btn-primary" onClick={onSave} disabled={updateUser.isPending || !formValid}>
              {updateUser.isPending ? "Saving..." : "Save Changes"}
            </Button>
            <Button variant="ghost" className="btn-ghost" onClick={() => user && setProfileData({
              name: user.full_name || "",
              email: user.email || "",
              emailVerified: profileData.emailVerified,
              notifications: profileData.notifications,
            })}>Cancel</Button>
          </div>
        </CardContent>
      </Card>

      {/* Password & Security */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Shield size={18} className="text-primary" />
            Password & Security
          </CardTitle>
          <CardDescription>
            Manage your password and account security settings
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="flex items-center justify-between p-3 rounded-lg bg-background/30">
            <div>
              <h4 className="font-medium">Password</h4>
              <p className="text-sm text-muted-foreground">Last changed 3 months ago</p>
            </div>
            <Button variant="outline" className="glass-button" aria-label="Change password">Change Password</Button>
          </div>
          
          <Separator className="bg-white/10" />
          
          <div className="flex items-center justify-between p-3 rounded-lg bg-background/30">
            <div>
              <h4 className="font-medium">Two-Factor Authentication</h4>
              <p className="text-sm text-muted-foreground">Add an extra layer of security to your account</p>
            </div>
            <Button variant="outline" className="glass-button" aria-label="Enable two-factor authentication">Enable 2FA</Button>
          </div>
        </CardContent>
      </Card>

      {/* Notification Preferences */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Bell size={18} className="text-primary" />
            Notification Preferences
          </CardTitle>
          <CardDescription>
            Choose how you want to receive notifications and updates
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="flex items-center justify-between p-3 rounded-lg bg-background/30">
            <div>
              <h4 className="font-medium">Email Notifications</h4>
              <p className="text-sm text-muted-foreground">Receive audit reports and alerts via email</p>
            </div>
            <Switch 
              checked={profileData.notifications.email}
              onCheckedChange={(checked) => setProfileData({
                ...profileData, 
                notifications: {...profileData.notifications, email: checked}
              })}
              aria-label="Toggle email notifications"
            />
          </div>
          
          <div className="flex items-center justify-between p-3 rounded-lg bg-background/30">
            <div>
              <h4 className="font-medium">Browser Notifications</h4>
              <p className="text-sm text-muted-foreground">Get real-time notifications in your browser</p>
            </div>
            <Switch 
              checked={profileData.notifications.push}
              onCheckedChange={(checked) => setProfileData({
                ...profileData, 
                notifications: {...profileData.notifications, push: checked}
              })}
              aria-label="Toggle browser notifications"
            />
          </div>
          
          <div className="flex items-center justify-between p-3 rounded-lg bg-background/30">
            <div>
              <h4 className="font-medium">Marketing Communications</h4>
              <p className="text-sm text-muted-foreground">Receive product updates and tips</p>
            </div>
            <Switch 
              checked={profileData.notifications.marketing}
              onCheckedChange={(checked) => setProfileData({
                ...profileData, 
                notifications: {...profileData.notifications, marketing: checked}
              })}
              aria-label="Toggle marketing communications"
            />
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default ProfileSettings;