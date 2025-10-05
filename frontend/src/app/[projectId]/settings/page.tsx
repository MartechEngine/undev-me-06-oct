'use client';

import React, { useState, useEffect } from "react";
import { usePathname, useRouter, useParams } from "next/navigation";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { 
  Settings as SettingsIcon,
  User,
  CreditCard,
  Shield,
  Zap,
  Database,
  HelpCircle
} from "lucide-react";
import ProfileSettings from "@/components/settings/ProfileSettings";
import BillingCreditsSettings from "@/components/settings/BillingCreditsSettings";
import SecuritySettings from "@/components/settings/SecuritySettings";
import IntegrationsSettings from "@/components/settings/IntegrationsSettings";
import SystemSettings from "@/components/settings/SystemSettings";
import SupportSettings from "@/components/settings/SupportSettings";

export default function Settings() {
  const pathname = usePathname();
  const router = useRouter();
  const { projectId } = useParams<{ projectId: string }>();
  const [activeTab, setActiveTab] = useState("profile");
  const orderedTabs = [
    "profile",
    "billing",
    "security",
    "integrations",
    "system",
    "support",
  ] as const;

  // Handle URL-based tab navigation
  useEffect(() => {
    const path = pathname || "/";
    // Expecting /{projectId}/settings or /{projectId}/settings/{slug}
    if (path.endsWith(`/${projectId}/settings`) || path.endsWith(`/${projectId}/settings/`)) {
      setActiveTab("profile");
    } else if (path.includes(`/${projectId}/settings/`)) {
      const tabName = path.split(`/${projectId}/settings/`)[1];
      const tabMap: { [key: string]: string } = {
        "profile": "profile",
        "billing-credits": "billing", 
        "security": "security",
        "integrations": "integrations",
        "system": "system",
        "support": "support"
      };
      
      if (tabMap[tabName]) {
        setActiveTab(tabMap[tabName]);
      }
    }
  }, [pathname, projectId]);

  const handleTabChange = (value: string) => {
    setActiveTab(value);
    const urlMap: { [key: string]: string } = {
      "profile": `/${projectId}/settings/profile`,
      "billing": `/${projectId}/settings/billing-credits`,
      "security": `/${projectId}/settings/security`, 
      "integrations": `/${projectId}/settings/integrations`,
      "system": `/${projectId}/settings/system`,
      "support": `/${projectId}/settings/support`
    };
    router.push(urlMap[value] || `/${projectId}/settings`);
  };

  const onTabsKeyDown: React.KeyboardEventHandler<HTMLDivElement> = (e) => {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    e.preventDefault();
    const currentIndex = orderedTabs.indexOf(activeTab as typeof orderedTabs[number]);
    const delta = e.key === 'ArrowRight' ? 1 : -1;
    const nextIndex = (currentIndex + delta + orderedTabs.length) % orderedTabs.length;
    handleTabChange(orderedTabs[nextIndex]);
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="glass-card p-6 rounded-xl">
        <div className="flex items-center gap-3">
          <SettingsIcon className="h-8 w-8 text-primary" />
          <div>
            <h1 className="text-3xl font-bold text-gradient">Settings</h1>
            <p className="text-muted-foreground">
              Manage your account, billing, security, and project configurations
            </p>
          </div>
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={handleTabChange} className="space-y-4" aria-label="Settings sections" onKeyDown={onTabsKeyDown}>
        <TabsList className="glass-card grid grid-cols-4 lg:grid-cols-6 w-full" role="tablist">
          <TabsTrigger value="profile" id="tab-profile" aria-controls="panel-profile" className="flex items-center gap-2">
            <User size={16} />
            <span className="hidden sm:inline">Profile</span>
          </TabsTrigger>
          <TabsTrigger value="billing" id="tab-billing" aria-controls="panel-billing" className="flex items-center gap-2">
            <CreditCard size={16} />
            <span className="hidden sm:inline">Billing</span>
          </TabsTrigger>
          <TabsTrigger value="security" id="tab-security" aria-controls="panel-security" className="flex items-center gap-2">
            <Shield size={16} />
            <span className="hidden sm:inline">Security</span>
          </TabsTrigger>
          <TabsTrigger value="integrations" id="tab-integrations" aria-controls="panel-integrations" className="flex items-center gap-2">
            <Zap size={16} />
            <span className="hidden sm:inline">Integrations</span>
          </TabsTrigger>
          <TabsTrigger value="system" id="tab-system" aria-controls="panel-system" className="flex items-center gap-2">
            <Database size={16} />
            <span className="hidden sm:inline">System</span>
          </TabsTrigger>
          <TabsTrigger value="support" id="tab-support" aria-controls="panel-support" className="flex items-center gap-2">
            <HelpCircle size={16} />
            <span className="hidden sm:inline">Support</span>
          </TabsTrigger>
        </TabsList>

        <TabsContent value="profile" id="panel-profile" role="tabpanel" aria-labelledby="tab-profile" className="space-y-4">
          <ProfileSettings />
        </TabsContent>

        <TabsContent value="billing" id="panel-billing" role="tabpanel" aria-labelledby="tab-billing" className="space-y-4">
          <BillingCreditsSettings />
        </TabsContent>

        <TabsContent value="security" id="panel-security" role="tabpanel" aria-labelledby="tab-security" className="space-y-4">
          <SecuritySettings />
        </TabsContent>

        <TabsContent value="integrations" id="panel-integrations" role="tabpanel" aria-labelledby="tab-integrations" className="space-y-4">
          <IntegrationsSettings />
        </TabsContent>

        <TabsContent value="system" id="panel-system" role="tabpanel" aria-labelledby="tab-system" className="space-y-4">
          <SystemSettings />
        </TabsContent>

        <TabsContent value="support" id="panel-support" role="tabpanel" aria-labelledby="tab-support" className="space-y-4">
          <SupportSettings />
        </TabsContent>
      </Tabs>
    </div>
  );
}