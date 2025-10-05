"use client";

import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import {
  Shield,
  AlertTriangle,
  CheckCircle,
  XCircle,
  Eye,
  Lock,
  Activity,
  Users,
  Globe,
  Server,
  Clock,
  TrendingUp,
  FileText,
} from "lucide-react";
import PageTitle from "@/components/common/PageTitle";

interface SecurityEvent {
  id: string;
  type: "login_attempt" | "rate_limit" | "suspicious_activity" | "policy_violation";
  severity: "low" | "medium" | "high" | "critical";
  description: string;
  user: string;
  ip: string;
  timestamp: string;
  status: "resolved" | "investigating" | "false_positive";
}

interface LoginAnalytics {
  totalLogins: number;
  successfulLogins: number;
  failedLogins: number;
  suspiciousPatterns: number;
  geographicDistribution: { country: string; count: number }[];
}

export default function SecurityManagement() {
  const [selectedTab, setSelectedTab] = useState("dashboard");

  // Mock data - in real app this would come from API
  const securityEvents: SecurityEvent[] = [
    {
      id: "1",
      type: "suspicious_activity",
      severity: "high",
      description: "Multiple failed login attempts from unusual location",
      user: "john.doe@example.com",
      ip: "192.168.1.100",
      timestamp: "2024-01-15T10:30:00Z",
      status: "investigating",
    },
    {
      id: "2",
      type: "rate_limit",
      severity: "medium",
      description: "API rate limit exceeded for scan operations",
      user: "jane.smith@example.com",
      ip: "10.0.0.50",
      timestamp: "2024-01-15T09:15:00Z",
      status: "resolved",
    },
    {
      id: "3",
      type: "login_attempt",
      severity: "low",
      description: "Successful login from new device",
      user: "admin@example.com",
      ip: "203.0.113.1",
      timestamp: "2024-01-15T08:45:00Z",
      status: "resolved",
    },
  ];

  const loginAnalytics: LoginAnalytics = {
    totalLogins: 1247,
    successfulLogins: 1189,
    failedLogins: 58,
    suspiciousPatterns: 12,
    geographicDistribution: [
      { country: "United States", count: 45 },
      { country: "United Kingdom", count: 23 },
      { country: "Germany", count: 18 },
      { country: "Canada", count: 12 },
      { country: "Others", count: 8 },
    ],
  };

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case "critical":
        return "bg-red-500";
      case "high":
        return "bg-orange-500";
      case "medium":
        return "bg-yellow-500";
      case "low":
        return "bg-blue-500";
      default:
        return "bg-gray-500";
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "resolved":
        return <Badge className="bg-green-500">Resolved</Badge>;
      case "investigating":
        return <Badge className="bg-orange-500">Investigating</Badge>;
      case "false_positive":
        return <Badge variant="secondary">False Positive</Badge>;
      default:
        return <Badge variant="outline">{status}</Badge>;
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <PageTitle subtitle="Monitor security threats, manage access controls, and ensure compliance">
        Security Management
      </PageTitle>

      <Tabs value={selectedTab} onValueChange={setSelectedTab}>
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="dashboard">Security Dashboard</TabsTrigger>
          <TabsTrigger value="monitoring">Audit & Monitoring</TabsTrigger>
          <TabsTrigger value="response">Incident Response</TabsTrigger>
        </TabsList>

        <TabsContent value="dashboard" className="space-y-6">
          {/* Security Overview Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Threat Level</CardTitle>
                <Shield className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-green-600">Low</div>
                <p className="text-xs text-muted-foreground">
                  No active threats detected
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Failed Logins</CardTitle>
                <XCircle className="h-4 w-4 text-red-500" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{loginAnalytics.failedLogins}</div>
                <p className="text-xs text-muted-foreground">
                  {((loginAnalytics.failedLogins / loginAnalytics.totalLogins) * 100).toFixed(1)}% failure rate
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Suspicious Activity</CardTitle>
                <AlertTriangle className="h-4 w-4 text-orange-500" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{loginAnalytics.suspiciousPatterns}</div>
                <p className="text-xs text-muted-foreground">
                  Patterns detected today
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Security Score</CardTitle>
                <CheckCircle className="h-4 w-4 text-green-600" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">92%</div>
                <p className="text-xs text-muted-foreground">
                  System security rating
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Recent Security Events */}
          <Card>
            <CardHeader>
              <CardTitle>Recent Security Events</CardTitle>
              <CardDescription>
                Latest security events and threat detection
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {securityEvents.map((event) => (
                  <div key={event.id} className="flex items-center justify-between p-4 border rounded-lg">
                    <div className="flex items-center space-x-4">
                      <div className={`p-2 rounded-full text-white ${getSeverityColor(event.severity)}`}>
                        <Shield className="h-4 w-4" />
                      </div>
                      <div>
                        <p className="font-medium">{event.description}</p>
                        <p className="text-sm text-muted-foreground">
                          {event.user} • {event.ip} • {new Date(event.timestamp).toLocaleString()}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center space-x-2">
                      {getStatusBadge(event.status)}
                      <Button variant="ghost" size="sm">
                        <Eye className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="monitoring" className="space-y-6">
          {/* Login Analytics */}
          <Card>
            <CardHeader>
              <CardTitle>Login Analytics</CardTitle>
              <CardDescription>
                Authentication patterns and geographic distribution
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="text-center">
                  <div className="text-3xl font-bold text-green-600">
                    {loginAnalytics.successfulLogins}
                  </div>
                  <p className="text-sm text-muted-foreground">Successful Logins</p>
                </div>
                <div className="text-center">
                  <div className="text-3xl font-bold text-red-600">
                    {loginAnalytics.failedLogins}
                  </div>
                  <p className="text-sm text-muted-foreground">Failed Logins</p>
                </div>
                <div className="text-center">
                  <div className="text-3xl font-bold text-blue-600">
                    {loginAnalytics.totalLogins}
                  </div>
                  <p className="text-sm text-muted-foreground">Total Attempts</p>
                </div>
              </div>

              <div className="mt-6">
                <h4 className="text-lg font-medium mb-4">Geographic Distribution</h4>
                <div className="space-y-2">
                  {loginAnalytics.geographicDistribution.map((item, index) => (
                    <div key={index} className="flex items-center justify-between">
                      <span className="text-sm">{item.country}</span>
                      <div className="flex items-center space-x-2">
                        <div className="w-24 bg-muted rounded-full h-2">
                          <div
                            className="bg-blue-500 h-2 rounded-full"
                            style={{ width: `${(item.count / Math.max(...loginAnalytics.geographicDistribution.map(i => i.count))) * 100}%` }}
                          />
                        </div>
                        <span className="text-sm text-muted-foreground w-8">{item.count}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* API Security */}
          <Card>
            <CardHeader>
              <CardTitle>API Security Metrics</CardTitle>
              <CardDescription>
                Endpoint usage, rate limiting, and security patterns
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Rate Limit Violations</span>
                    <Badge variant="outline">12 today</Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm">API Key Issues</span>
                    <Badge variant="outline">3 active</Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Suspicious Requests</span>
                    <Badge variant="destructive">5 blocked</Badge>
                  </div>
                </div>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Endpoint Health</span>
                    <Badge className="bg-green-500">98.5%</Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Security Headers</span>
                    <Badge className="bg-green-500">Compliant</Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm">SSL/TLS</span>
                    <Badge className="bg-green-500">A+ Rating</Badge>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="response" className="space-y-6">
          {/* Active Incidents */}
          <Card>
            <CardHeader>
              <CardTitle>Active Incidents</CardTitle>
              <CardDescription>
                Current security incidents requiring attention
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Alert>
                <AlertTriangle className="h-4 w-4" />
                <AlertTitle>Security Investigation Required</AlertTitle>
                <AlertDescription>
                  Multiple failed login attempts detected from unusual IP addresses.
                  Investigation in progress - users notified of temporary restrictions.
                </AlertDescription>
              </Alert>

              <div className="mt-6 space-y-4">
                <div className="flex items-center justify-between p-4 border rounded-lg">
                  <div className="flex items-center space-x-3">
                    <div className="p-2 bg-orange-500 rounded-full text-white">
                      <Shield className="h-4 w-4" />
                    </div>
                    <div>
                      <p className="font-medium">Suspicious Login Pattern</p>
                      <p className="text-sm text-muted-foreground">
                        5 failed attempts • High severity • 2 hours ago
                      </p>
                    </div>
                  </div>
                  <Badge className="bg-orange-500">Investigating</Badge>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Response Playbooks */}
          <Card>
            <CardHeader>
              <CardTitle>Incident Response Playbooks</CardTitle>
              <CardDescription>
                Automated workflows for common security scenarios
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Brute Force Attack</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="text-sm text-muted-foreground mb-3">
                      Automated response to multiple failed login attempts
                    </p>
                    <div className="space-y-2">
                      <div className="flex items-center text-sm">
                        <CheckCircle className="h-3 w-3 text-green-500 mr-2" />
                        Temporary account lockout (15 minutes)
                      </div>
                      <div className="flex items-center text-sm">
                        <CheckCircle className="h-3 w-3 text-green-500 mr-2" />
                        IP address blocking
                      </div>
                      <div className="flex items-center text-sm">
                        <CheckCircle className="h-3 w-3 text-green-500 mr-2" />
                        Security team notification
                      </div>
                    </div>
                  </CardContent>
                </Card>

                <Card>
                  <CardHeader>
                    <CardTitle className="text-base">Rate Limit Violation</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <p className="text-sm text-muted-foreground mb-3">
                      Response to API rate limit violations
                    </p>
                    <div className="space-y-2">
                      <div className="flex items-center text-sm">
                        <CheckCircle className="h-3 w-3 text-green-500 mr-2" />
                        Temporary throttling
                      </div>
                      <div className="flex items-center text-sm">
                        <CheckCircle className="h-3 w-3 text-green-500 mr-2" />
                        Usage pattern analysis
                      </div>
                      <div className="flex items-center text-sm">
                        <CheckCircle className="h-3 w-3 text-green-500 mr-2" />
                        User notification
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
