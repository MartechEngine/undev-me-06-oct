import React from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { 
  Database, 
  Download, 
  Trash2, 
  Shield, 
  FileText,
  AlertTriangle,
  ExternalLink
} from "lucide-react";
import { useDevStatus } from "@/hooks/useApi";

const SystemSettings = () => {
  const dev = useDevStatus();
  const handleDataExport = (type: string) => {
    console.log(`Exporting ${type} data`);
    // Handle data export logic
  };

  const handleAccountDeletion = () => {
    console.log('Account deletion requested');
    // Handle account deletion logic
  };

  const exportOptions = [
    {
      type: "audit-data",
      title: "Site Audit Data",
      description: "All audit results, issues, and recommendations",
      format: "JSON/CSV"
    },
    {
      type: "keyword-data", 
      title: "Keyword & Rankings Data",
      description: "Tracked keywords, rankings, and performance history",
      format: "CSV"
    },
    {
      type: "content-data",
      title: "Content Analysis Data", 
      description: "Content briefs, AI-generated content, and assets",
      format: "JSON/Markdown"
    },
    {
      type: "competitor-data",
      title: "Competitor Intelligence",
      description: "Competitor analysis, SERP data, and insights",
      format: "JSON"
    },
    {
      type: "all-data",
      title: "Complete Data Export",
      description: "Everything - full account data backup",
      format: "ZIP Archive"
    }
  ];

  return (
    <div className="space-y-6">
      {/* Environment & Dev Status */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Shield size={18} className="text-primary" />
            Environment & Dev Status
          </CardTitle>
          <CardDescription>
            Runtime flags and mock services for this environment
          </CardDescription>
        </CardHeader>
        <CardContent>
          {dev.data ? (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
              <div className="p-3 rounded-lg glass-button">
                <div className="font-medium mb-1">Environment</div>
                <div>Dev Mode: <strong>{String(dev.data.environment.dev_mode)}</strong></div>
                {dev.data.environment.frontend_url && (<div>Frontend URL: {dev.data.environment.frontend_url}</div>)}
                {dev.data.environment.api_base && (<div>API Base: {dev.data.environment.api_base}</div>)}
                {dev.data.environment.log_level && (<div>Log Level: {dev.data.environment.log_level}</div>)}
              </div>
              <div className="p-3 rounded-lg glass-button">
                <div className="font-medium mb-1">Payment System</div>
                <div>Currency: {dev.data.payment_system.currency ?? '—'}</div>
                <div>Credit Value USD: {dev.data.payment_system.credit_value_usd ?? '—'}</div>
                <div>Gateways: {(dev.data.payment_system.available_gateways || []).join(', ') || '—'}</div>
              </div>
              <div className="p-3 rounded-lg glass-button">
                <div className="font-medium mb-1">Real-time Services</div>
                <div>SSE Active: {String(dev.data.real_time_services.sse_manager_active)}</div>
                <div>Active Scans: {dev.data.real_time_services.scan_orchestrator_active ?? 0}</div>
              </div>
            </div>
          ) : (
            <div className="text-sm text-muted-foreground">{dev.isLoading ? 'Loading environment status...' : 'No status available.'}</div>
          )}
        </CardContent>
      </Card>

      {/* Data Export */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Database size={18} className="text-primary" />
            Data Export
          </CardTitle>
          <CardDescription>
            Export your data for backup or migration purposes
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {exportOptions.map((option) => (
              <div key={option.type} className="flex items-center justify-between p-4 rounded-lg glass-button">
                <div className="flex items-start gap-3">
                  <FileText size={20} className="text-primary mt-0.5" />
                  <div>
                    <div className="font-medium">{option.title}</div>
                    <div className="text-sm text-muted-foreground">{option.description}</div>
                    <div className="text-xs text-muted-foreground mt-1">Format: {option.format}</div>
                  </div>
                </div>
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={() => handleDataExport(option.type)}
                  className="glass-button"
                >
                  <Download size={14} className="mr-1" />
                  Export
                </Button>
              </div>
            ))}
          </div>

          <Alert className="mt-6 glass-card border-primary/50">
            <Shield className="h-4 w-4 text-primary" />
            <AlertDescription className="text-primary-foreground">
              <strong>Privacy Notice:</strong> Exported data includes all your project information. 
              Handle exported files securely and delete them when no longer needed.
            </AlertDescription>
          </Alert>
        </CardContent>
      </Card>

      {/* Privacy Controls */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Shield size={18} className="text-primary" />
            Privacy & Data Controls
          </CardTitle>
          <CardDescription>
            Manage how your data is stored and processed
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="p-4 rounded-lg glass-button">
              <h4 className="font-medium mb-2">Data Retention</h4>
              <p className="text-sm text-muted-foreground mb-3">
                Your data is retained for as long as your account is active. 
                Deleted projects are purged after 30 days.
              </p>
              <Button variant="outline" size="sm" className="glass-button">
                <ExternalLink size={14} className="mr-1" />
                Learn More
              </Button>
            </div>
            
            <div className="p-4 rounded-lg glass-button">
              <h4 className="font-medium mb-2">Data Processing</h4>
              <p className="text-sm text-muted-foreground mb-3">
                We use your data to provide SEO insights and AI-powered recommendations. 
                Data is never shared with third parties.
              </p>
              <Button variant="outline" size="sm" className="glass-button">
                <ExternalLink size={14} className="mr-1" />
                Privacy Policy
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Account Deletion */}
      <Card className="glass-card border-destructive/50">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-destructive">
            <AlertTriangle size={18} />
            Delete Account
          </CardTitle>
          <CardDescription>
            Permanently delete your account and all associated data
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <Alert className="glass-card border-destructive/50">
            <AlertTriangle className="h-4 w-4 text-destructive" />
            <AlertDescription className="text-destructive">
              <strong>Warning:</strong> Account deletion is permanent and cannot be undone. 
              All projects, data, and settings will be permanently removed from our systems.
            </AlertDescription>
          </Alert>

          <div className="space-y-4">
            <div className="p-4 rounded-lg bg-destructive/10 border border-destructive/30">
              <h4 className="font-semibold text-destructive mb-2">What gets deleted:</h4>
              <ul className="text-sm text-muted-foreground space-y-1">
                <li>• All projects and site audit data</li>
                <li>• Keyword tracking and rankings history</li>
                <li>• Content briefs and AI-generated content</li>
                <li>• Competitor analysis and insights</li>
                <li>• Reports and scheduled exports</li>
                <li>• Account settings and preferences</li>
              </ul>
            </div>

            <div className="flex gap-3">
              <Button variant="outline" className="glass-button">
                Export Data First
              </Button>
              <Button 
                variant="destructive" 
                onClick={handleAccountDeletion}
                className="bg-destructive/90 hover:bg-destructive"
              >
                <Trash2 size={14} className="mr-1" />
                Delete My Account
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default SystemSettings;