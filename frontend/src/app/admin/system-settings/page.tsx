"use client";

import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { useToast } from "@/components/ui/use-toast";
import {
  Settings,
  Server,
  Database,
  Bell,
  Mail,
  Shield,
  Cpu,
  HardDrive,
  Network,
  Save,
  RefreshCw,
  AlertCircle,
} from "lucide-react";
import PageTitle from "@/components/common/PageTitle";

interface SystemConfig {
  maintenanceMode: boolean;
  featureFlags: {
    newDashboard: boolean;
    experimentalFeatures: boolean;
    betaFeatures: boolean;
  };
  limits: {
    maxCreditsPerUser: number;
    maxApiCallsPerMinute: number;
    maxFileUploadSize: number;
    maxConcurrentUsers: number;
  };
  integrations: {
    emailProvider: string;
    storageProvider: string;
    cdnEnabled: boolean;
  };
  notifications: {
    emailNotifications: boolean;
    slackIntegration: boolean;
    webhookUrl: string;
  };
}

export default function SystemSettings() {
  const [config, setConfig] = useState<SystemConfig>({
    maintenanceMode: false,
    featureFlags: {
      newDashboard: true,
      experimentalFeatures: false,
      betaFeatures: true,
    },
    limits: {
      maxCreditsPerUser: 10000,
      maxApiCallsPerMinute: 100,
      maxFileUploadSize: 50, // MB
      maxConcurrentUsers: 500,
    },
    integrations: {
      emailProvider: "sendgrid",
      storageProvider: "aws-s3",
      cdnEnabled: true,
    },
    notifications: {
      emailNotifications: true,
      slackIntegration: false,
      webhookUrl: "",
    },
  });

  const { toast } = useToast();

  const handleSaveConfig = () => {
    toast({
      title: "Configuration saved",
      description: "System settings have been updated successfully.",
    });
  };

  const handleResetToDefaults = () => {
    toast({
      title: "Configuration reset",
      description: "System settings have been reset to defaults.",
      variant: "destructive",
    });
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <PageTitle subtitle="Configure global system parameters and operational settings">
        System Settings & Configuration
      </PageTitle>

      <Tabs defaultValue="application" className="space-y-6">
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="application">Application Settings</TabsTrigger>
          <TabsTrigger value="performance">Performance & Scaling</TabsTrigger>
          <TabsTrigger value="notifications">Notifications & Communication</TabsTrigger>
          <TabsTrigger value="maintenance">Maintenance & Deployment</TabsTrigger>
        </TabsList>

        <TabsContent value="application" className="space-y-6">
          {/* Feature Flags */}
          <Card>
            <CardHeader>
              <CardTitle>Feature Flags</CardTitle>
              <CardDescription>
                Enable or disable features across the platform
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="flex items-center justify-between">
                <div>
                  <Label htmlFor="new-dashboard">New Dashboard Experience</Label>
                  <p className="text-sm text-muted-foreground">
                    Enable the redesigned dashboard with improved UX
                  </p>
                </div>
                <Switch
                  id="new-dashboard"
                  checked={config.featureFlags.newDashboard}
                  onCheckedChange={(checked) =>
                    setConfig({
                      ...config,
                      featureFlags: { ...config.featureFlags, newDashboard: checked }
                    })
                  }
                />
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <Label htmlFor="experimental">Experimental Features</Label>
                  <p className="text-sm text-muted-foreground">
                    Enable experimental features (use with caution)
                  </p>
                </div>
                <Switch
                  id="experimental"
                  checked={config.featureFlags.experimentalFeatures}
                  onCheckedChange={(checked) =>
                    setConfig({
                      ...config,
                      featureFlags: { ...config.featureFlags, experimentalFeatures: checked }
                    })
                  }
                />
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <Label htmlFor="beta">Beta Features</Label>
                  <p className="text-sm text-muted-foreground">
                    Enable beta features for early access
                  </p>
                </div>
                <Switch
                  id="beta"
                  checked={config.featureFlags.betaFeatures}
                  onCheckedChange={(checked) =>
                    setConfig({
                      ...config,
                      featureFlags: { ...config.featureFlags, betaFeatures: checked }
                    })
                  }
                />
              </div>
            </CardContent>
          </Card>

          {/* System Limits */}
          <Card>
            <CardHeader>
              <CardTitle>System Limits</CardTitle>
              <CardDescription>
                Configure resource limits and usage constraints
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="max-credits">Max Credits Per User</Label>
                  <Input
                    id="max-credits"
                    type="number"
                    value={config.limits.maxCreditsPerUser}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        limits: { ...config.limits, maxCreditsPerUser: parseInt(e.target.value) || 0 }
                      })
                    }
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="api-calls">Max API Calls Per Minute</Label>
                  <Input
                    id="api-calls"
                    type="number"
                    value={config.limits.maxApiCallsPerMinute}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        limits: { ...config.limits, maxApiCallsPerMinute: parseInt(e.target.value) || 0 }
                      })
                    }
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="file-size">Max File Upload Size (MB)</Label>
                  <Input
                    id="file-size"
                    type="number"
                    value={config.limits.maxFileUploadSize}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        limits: { ...config.limits, maxFileUploadSize: parseInt(e.target.value) || 0 }
                      })
                    }
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="concurrent-users">Max Concurrent Users</Label>
                  <Input
                    id="concurrent-users"
                    type="number"
                    value={config.limits.maxConcurrentUsers}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        limits: { ...config.limits, maxConcurrentUsers: parseInt(e.target.value) || 0 }
                      })
                    }
                  />
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Integrations */}
          <Card>
            <CardHeader>
              <CardTitle>Third-party Integrations</CardTitle>
              <CardDescription>
                Configure external service integrations
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="email-provider">Email Provider</Label>
                  <Select
                    value={config.integrations.emailProvider}
                    onValueChange={(value) =>
                      setConfig({
                        ...config,
                        integrations: { ...config.integrations, emailProvider: value }
                      })
                    }
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="sendgrid">SendGrid</SelectItem>
                      <SelectItem value="ses">Amazon SES</SelectItem>
                      <SelectItem value="postmark">Postmark</SelectItem>
                      <SelectItem value="mailgun">Mailgun</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label htmlFor="storage-provider">Storage Provider</Label>
                  <Select
                    value={config.integrations.storageProvider}
                    onValueChange={(value) =>
                      setConfig({
                        ...config,
                        integrations: { ...config.integrations, storageProvider: value }
                      })
                    }
                  >
                    <SelectTrigger>
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="aws-s3">AWS S3</SelectItem>
                      <SelectItem value="gcp-storage">Google Cloud Storage</SelectItem>
                      <SelectItem value="azure-blob">Azure Blob Storage</SelectItem>
                      <SelectItem value="local">Local Storage</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
              </div>
              <div className="flex items-center space-x-2">
                <Switch
                  id="cdn-enabled"
                  checked={config.integrations.cdnEnabled}
                  onCheckedChange={(checked) =>
                    setConfig({
                      ...config,
                      integrations: { ...config.integrations, cdnEnabled: checked }
                    })
                  }
                />
                <Label htmlFor="cdn-enabled">Enable CDN for static assets</Label>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="performance" className="space-y-6">
          {/* Resource Allocation */}
          <Card>
            <CardHeader>
              <CardTitle>Resource Allocation</CardTitle>
              <CardDescription>
                Configure CPU, memory, and storage allocation
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="text-center p-4 border rounded-lg">
                  <Cpu className="h-8 w-8 text-blue-500 mx-auto mb-2" />
                  <div className="text-2xl font-bold">2.5 GHz</div>
                  <p className="text-sm text-muted-foreground">CPU Allocation</p>
                </div>
                <div className="text-center p-4 border rounded-lg">
                  <HardDrive className="h-8 w-8 text-green-500 mx-auto mb-2" />
                  <div className="text-2xl font-bold">4 GB</div>
                  <p className="text-sm text-muted-foreground">Memory Limit</p>
                </div>
                <div className="text-center p-4 border rounded-lg">
                  <Database className="h-8 w-8 text-purple-500 mx-auto mb-2" />
                  <div className="text-2xl font-bold">50 GB</div>
                  <p className="text-sm text-muted-foreground">Storage Limit</p>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Cache Management */}
          <Card>
            <CardHeader>
              <CardTitle>Cache Management</CardTitle>
              <CardDescription>
                Configure caching and performance optimization
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <Label>Application Cache</Label>
                  <p className="text-sm text-muted-foreground">
                    In-memory cache for frequently accessed data
                  </p>
                </div>
                <Button variant="outline" size="sm">
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Clear Cache
                </Button>
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <Label>CDN Cache</Label>
                  <p className="text-sm text-muted-foreground">
                    Static asset caching via CDN
                  </p>
                </div>
                <Badge className="bg-green-500">Active</Badge>
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <Label>Database Query Cache</Label>
                  <p className="text-sm text-muted-foreground">
                    Query result caching for improved performance
                  </p>
                </div>
                <Button variant="outline" size="sm">
                  <RefreshCw className="h-4 w-4 mr-2" />
                  Invalidate
                </Button>
              </div>
            </CardContent>
          </Card>

          {/* Background Jobs */}
          <Card>
            <CardHeader>
              <CardTitle>Background Jobs</CardTitle>
              <CardDescription>
                Manage job queues and processing
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="text-center">
                  <div className="text-2xl font-bold">24</div>
                  <p className="text-sm text-muted-foreground">Queued Jobs</p>
                </div>
                <div className="text-center">
                  <div className="text-2xl font-bold">3</div>
                  <p className="text-sm text-muted-foreground">Active Workers</p>
                </div>
                <div className="text-center">
                  <div className="text-2xl font-bold">0</div>
                  <p className="text-sm text-muted-foreground">Failed Jobs</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="notifications" className="space-y-6">
          {/* System Notifications */}
          <Card>
            <CardHeader>
              <CardTitle>System Notifications</CardTitle>
              <CardDescription>
                Configure broadcast messages and alerts
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <Label htmlFor="email-notifications">Email Notifications</Label>
                  <p className="text-sm text-muted-foreground">
                    Send system notifications via email
                  </p>
                </div>
                <Switch
                  id="email-notifications"
                  checked={config.notifications.emailNotifications}
                  onCheckedChange={(checked) =>
                    setConfig({
                      ...config,
                      notifications: { ...config.notifications, emailNotifications: checked }
                    })
                  }
                />
              </div>

              <div className="flex items-center justify-between">
                <div>
                  <Label htmlFor="slack-integration">Slack Integration</Label>
                  <p className="text-sm text-muted-foreground">
                    Send alerts to Slack channels
                  </p>
                </div>
                <Switch
                  id="slack-integration"
                  checked={config.notifications.slackIntegration}
                  onCheckedChange={(checked) =>
                    setConfig({
                      ...config,
                      notifications: { ...config.notifications, slackIntegration: checked }
                    })
                  }
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="webhook-url">Webhook URL</Label>
                <Input
                  id="webhook-url"
                  placeholder="https://hooks.slack.com/..."
                  value={config.notifications.webhookUrl}
                  onChange={(e) =>
                    setConfig({
                      ...config,
                      notifications: { ...config.notifications, webhookUrl: e.target.value }
                    })
                  }
                />
              </div>
            </CardContent>
          </Card>

          {/* Alert Thresholds */}
          <Card>
            <CardHeader>
              <CardTitle>Alert Thresholds</CardTitle>
              <CardDescription>
                Configure when to send performance and error alerts
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="error-threshold">Error Rate Threshold (%)</Label>
                  <Input
                    id="error-threshold"
                    type="number"
                    placeholder="5"
                    min="0"
                    max="100"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="response-time">Response Time Threshold (ms)</Label>
                  <Input
                    id="response-time"
                    type="number"
                    placeholder="2000"
                  />
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="maintenance" className="space-y-6">
          {/* Maintenance Mode */}
          <Card>
            <CardHeader>
              <CardTitle>Maintenance Mode</CardTitle>
              <CardDescription>
                Schedule maintenance windows and manage service availability
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center justify-between">
                <div>
                  <Label htmlFor="maintenance-mode">Enable Maintenance Mode</Label>
                  <p className="text-sm text-muted-foreground">
                    Temporarily disable user access for maintenance
                  </p>
                </div>
                <Switch
                  id="maintenance-mode"
                  checked={config.maintenanceMode}
                  onCheckedChange={(checked) =>
                    setConfig({ ...config, maintenanceMode: checked })
                  }
                />
              </div>

              {config.maintenanceMode && (
                <div className="p-4 bg-orange-50 border border-orange-200 rounded-lg">
                  <div className="flex items-center space-x-2">
                    <AlertCircle className="h-4 w-4 text-orange-600" />
                    <span className="text-sm font-medium text-orange-800">
                      Maintenance Mode Active
                    </span>
                  </div>
                  <p className="text-sm text-orange-700 mt-1">
                    Users will see a maintenance page. Only admin users can access the system.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Scheduled Maintenance */}
          <Card>
            <CardHeader>
              <CardTitle>Scheduled Maintenance</CardTitle>
              <CardDescription>
                Plan and communicate scheduled maintenance windows
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="space-y-2">
                  <Label htmlFor="maintenance-date">Maintenance Date</Label>
                  <Input
                    id="maintenance-date"
                    type="date"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="start-time">Start Time</Label>
                  <Input
                    id="start-time"
                    type="time"
                  />
                </div>
                <div className="space-y-2">
                  <Label htmlFor="duration">Duration (hours)</Label>
                  <Input
                    id="duration"
                    type="number"
                    placeholder="2"
                  />
                </div>
              </div>
              <Button>Schedule Maintenance</Button>
            </CardContent>
          </Card>

          {/* System Health */}
          <Card>
            <CardHeader>
              <CardTitle>System Health</CardTitle>
              <CardDescription>
                Current system status and health indicators
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="text-center p-4 border rounded-lg">
                  <Server className="h-8 w-8 text-green-500 mx-auto mb-2" />
                  <div className="text-lg font-bold text-green-600">Healthy</div>
                  <p className="text-sm text-muted-foreground">Backend Services</p>
                </div>
                <div className="text-center p-4 border rounded-lg">
                  <Database className="h-8 w-8 text-green-500 mx-auto mb-2" />
                  <div className="text-lg font-bold text-green-600">Online</div>
                  <p className="text-sm text-muted-foreground">Database</p>
                </div>
                <div className="text-center p-4 border rounded-lg">
                  <Network className="h-8 w-8 text-green-500 mx-auto mb-2" />
                  <div className="text-lg font-bold text-green-600">Active</div>
                  <p className="text-sm text-muted-foreground">External APIs</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>

      {/* Action Buttons */}
      <div className="flex justify-end space-x-4">
        <Button variant="outline" onClick={handleResetToDefaults}>
          Reset to Defaults
        </Button>
        <Button onClick={handleSaveConfig}>
          <Save className="h-4 w-4 mr-2" />
          Save Configuration
        </Button>
      </div>
    </div>
  );
}
