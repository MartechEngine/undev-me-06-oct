import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { 
  Zap, 
  ExternalLink, 
  Check, 
  RefreshCw,
  Unlink,
  Info
} from "lucide-react";
import { useProjectId } from "@/lib/useRouteParams";
import { useGscTopKeywords } from "@/hooks/useApi";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

const IntegrationsSettings = () => {
  const projectIdNum = useProjectId();
  const [days, setDays] = useState<number>(28);
  const [limit, setLimit] = useState<number>(10);
  const gsc = useGscTopKeywords(projectIdNum || 0, days, limit);
  const [integrations, setIntegrations] = useState([
    { 
      id: 'gsc',
      name: "Google Search Console", 
      status: "Connected", 
      icon: "🔍", 
      description: "Monitor search performance and indexing status",
      lastSync: "2 hours ago",
      account: "john.doe@example.com",
      properties: ["app-martechengine.com", "blog.martechengine.com"]
    },
    { 
      id: 'ga',
      name: "Google Analytics", 
      status: "Connected", 
      icon: "📊", 
      description: "Track website performance and user behavior",
      lastSync: "1 hour ago",
      account: "john.doe@example.com",
      properties: ["UA-123456789-1"]
    }
  ]);

  const [pendingIntegrations] = useState([
    {
      id: 'gtm',
      name: "Google Tag Manager",
      icon: "🏷️",
      description: "Manage tracking codes and marketing tags",
      status: "Available"
    },
    {
      id: 'gads',
      name: "Google Ads",
      icon: "💰",
      description: "Track ad performance and conversion data",
      status: "Available"
    }
  ]);

  const handleReconnect = (integrationId: string) => {
    // Handle OAuth reconnection
    console.log('Reconnecting:', integrationId);
  };

  const handleDisconnect = (integrationId: string) => {
    // Handle integration disconnection
    setIntegrations(integrations.map(integration => 
      integration.id === integrationId 
        ? { ...integration, status: "Disconnected" }
        : integration
    ));
  };

  const handleConnect = (integrationId: string) => {
    // Handle new integration connection
    console.log('Connecting:', integrationId);
  };

  return (
    <div className="space-y-6">
      {/* GSC Top Keywords */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Zap size={18} className="text-primary" />
            GSC Top Keywords
          </CardTitle>
          <CardDescription>
            Your top performing queries by clicks and impressions
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-3 mb-4">
            <div className="text-xs text-muted-foreground">Range</div>
            <Select value={String(days)} onValueChange={(v) => setDays(Number(v))}>
              <SelectTrigger className="w-28"><SelectValue placeholder="Days" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="7">Last 7 days</SelectItem>
                <SelectItem value="28">Last 28 days</SelectItem>
                <SelectItem value="90">Last 90 days</SelectItem>
              </SelectContent>
            </Select>
            <div className="text-xs text-muted-foreground">Limit</div>
            <Select value={String(limit)} onValueChange={(v) => setLimit(Number(v))}>
              <SelectTrigger className="w-24"><SelectValue placeholder="Limit" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="5">5</SelectItem>
                <SelectItem value="10">10</SelectItem>
                <SelectItem value="20">20</SelectItem>
              </SelectContent>
            </Select>
          </div>
          {gsc.data?.keywords?.length ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {gsc.data.keywords.map((kw, idx) => (
                <div key={idx} className="p-3 rounded-lg glass-button flex items-center justify-between">
                  <div className="space-y-1">
                    <div className="font-medium text-sm">{kw.query}</div>
                    <div className="text-xs text-muted-foreground">
                      Clicks: {kw.total_clicks} · Impr: {kw.total_impressions}
                    </div>
                  </div>
                  <div className="text-right text-xs">
                    <div>CTR: {(kw.avg_ctr * 100).toFixed(1)}%</div>
                    <div>Pos: {kw.avg_position.toFixed(1)}</div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-sm text-muted-foreground">{gsc.isLoading ? "Loading GSC data..." : "No GSC keywords available."}</div>
          )}
        </CardContent>
      </Card>

      {/* Connected Services */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Zap size={18} className="text-primary" />
            Google Services
          </CardTitle>
          <CardDescription>
            Manage your Google service connections for enhanced data collection
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {integrations.map((integration) => (
              <div key={integration.id} className="p-4 rounded-lg glass-button space-y-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-start gap-4">
                    <div className="text-2xl">{integration.icon}</div>
                    <div className="space-y-1">
                      <div className="font-medium">{integration.name}</div>
                      <div className="text-sm text-muted-foreground">{integration.description}</div>
                      <div className="text-xs text-muted-foreground">
                        Connected to: {integration.account}
                      </div>
                      <div className="text-xs text-muted-foreground">
                        Last sync: {integration.lastSync}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge className="bg-primary/20 text-primary">
                      <Check size={12} className="mr-1" />
                      Connected
                    </Badge>
                  </div>
                </div>

                <div className="space-y-2">
                  <div className="text-sm font-medium">Connected Properties:</div>
                  <div className="flex flex-wrap gap-2">
                    {integration.properties.map((property, index) => (
                      <Badge key={index} variant="outline" className="glass-button text-xs">
                        {property}
                      </Badge>
                    ))}
                  </div>
                </div>

                <div className="flex gap-2">
                  <Button 
                    variant="outline" 
                    size="sm" 
                    onClick={() => handleReconnect(integration.id)}
                    className="glass-button"
                  >
                    <RefreshCw size={14} className="mr-1" />
                    Reconnect
                  </Button>
                  <Button 
                    variant="outline" 
                    size="sm"
                    onClick={() => handleDisconnect(integration.id)}
                    className="text-destructive hover:bg-destructive/10 border-destructive/50"
                  >
                    <Unlink size={14} className="mr-1" />
                    Disconnect
                  </Button>
                  <Button variant="outline" size="sm" className="glass-button">
                    <ExternalLink size={14} className="mr-1" />
                    Configure
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Available Integrations */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle>Available Integrations</CardTitle>
          <CardDescription>
            Connect additional services to enhance your SEO analysis
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {pendingIntegrations.map((integration) => (
              <div key={integration.id} className="p-4 rounded-lg glass-button">
                <div className="flex items-start justify-between mb-3">
                  <div className="flex items-start gap-3">
                    <div className="text-xl">{integration.icon}</div>
                    <div>
                      <div className="font-medium">{integration.name}</div>
                      <div className="text-sm text-muted-foreground">{integration.description}</div>
                    </div>
                  </div>
                  <Badge variant="outline" className="glass-button">
                    Coming Soon
                  </Badge>
                </div>
                <Button 
                  variant="outline" 
                  size="sm"
                  disabled
                  className="w-full glass-button"
                  onClick={() => handleConnect(integration.id)}
                >
                  <ExternalLink size={14} className="mr-1" />
                  Connect
                </Button>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Integration Info */}
      <Alert className="glass-card border-primary/50">
        <Info className="h-4 w-4 text-primary" />
        <AlertDescription className="text-primary-foreground">
          <strong>OAuth Security:</strong> All integrations use secure OAuth 2.0 authentication. 
          We only access data necessary for SEO analysis and never store sensitive credentials.
        </AlertDescription>
      </Alert>
    </div>
  );
};

export default IntegrationsSettings;