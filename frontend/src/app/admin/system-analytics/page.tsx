"use client";

import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  BarChart3,
  TrendingUp,
  Users,
  Activity,
  Server,
  Database,
  Network,
  DollarSign,
  Target,
  Clock,
  Zap,
  Download,
  RefreshCw,
} from "lucide-react";
import PageTitle from "@/components/common/PageTitle";

interface MetricData {
  name: string;
  value: number;
  change: number;
  changeType: "positive" | "negative" | "neutral";
  period: string;
}

interface UserAnalytics {
  totalUsers: number;
  activeUsers: number;
  newUsers: number;
  userGrowth: number;
  retentionRate: number;
  churnRate: number;
}

interface PerformanceMetrics {
  averageResponseTime: number;
  errorRate: number;
  uptime: number;
  throughput: number;
  concurrentUsers: number;
}

interface BusinessMetrics {
  totalRevenue: number;
  averageRevenuePerUser: number;
  creditConsumption: number;
  creditPurchases: number;
  subscriptionValue: number;
}

export default function SystemAnalytics() {
  const [selectedTab, setSelectedTab] = useState("performance");
  const [timeRange, setTimeRange] = useState("30d");

  // Mock data - in real app this would come from API
  const performanceMetrics: PerformanceMetrics = {
    averageResponseTime: 245,
    errorRate: 0.12,
    uptime: 99.8,
    throughput: 1250,
    concurrentUsers: 342,
  };

  const userAnalytics: UserAnalytics = {
    totalUsers: 1247,
    activeUsers: 892,
    newUsers: 156,
    userGrowth: 12.5,
    retentionRate: 87.3,
    churnRate: 2.1,
  };

  const businessMetrics: BusinessMetrics = {
    totalRevenue: 45670,
    averageRevenuePerUser: 36.65,
    creditConsumption: 187500,
    creditPurchases: 245000,
    subscriptionValue: 12450,
  };

  const keyMetrics: MetricData[] = [
    {
      name: "Total Users",
      value: userAnalytics.totalUsers,
      change: 12.5,
      changeType: "positive",
      period: "vs last month",
    },
    {
      name: "Active Users",
      value: userAnalytics.activeUsers,
      change: 8.3,
      changeType: "positive",
      period: "vs last month",
    },
    {
      name: "Revenue",
      value: businessMetrics.totalRevenue,
      change: 18.7,
      changeType: "positive",
      period: "vs last month",
    },
    {
      name: "Response Time",
      value: performanceMetrics.averageResponseTime,
      change: -5.2,
      changeType: "positive",
      period: "vs last month",
    },
    {
      name: "Error Rate",
      value: performanceMetrics.errorRate,
      change: -15.3,
      changeType: "positive",
      period: "vs last month",
    },
    {
      name: "Uptime",
      value: performanceMetrics.uptime,
      change: 0.2,
      changeType: "positive",
      period: "vs last month",
    },
  ];

  const getChangeColor = (changeType: string) => {
    switch (changeType) {
      case "positive":
        return "text-green-600";
      case "negative":
        return "text-red-600";
      default:
        return "text-gray-600";
    }
  };

  const getChangeIcon = (changeType: string) => {
    switch (changeType) {
      case "positive":
        return <TrendingUp className="h-3 w-3" />;
      case "negative":
        return <TrendingUp className="h-3 w-3 rotate-180" />;
      default:
        return null;
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex justify-between items-start">
        <div>
          <PageTitle subtitle="Deep system insights, performance monitoring, and operational intelligence">
            System Analytics & Performance
          </PageTitle>
        </div>
        <div className="flex gap-2">
          <select
            value={timeRange}
            onChange={(e) => setTimeRange(e.target.value)}
            className="px-3 py-2 border rounded-md text-sm"
          >
            <option value="7d">Last 7 days</option>
            <option value="30d">Last 30 days</option>
            <option value="90d">Last 90 days</option>
            <option value="1y">Last year</option>
          </select>
          <Button variant="outline">
            <RefreshCw className="h-4 w-4 mr-2" />
            Refresh
          </Button>
          <Button>
            <Download className="h-4 w-4 mr-2" />
            Export
          </Button>
        </div>
      </div>

      <Tabs value={selectedTab} onValueChange={setSelectedTab}>
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="performance">Performance Analytics</TabsTrigger>
          <TabsTrigger value="users">User & Usage Analytics</TabsTrigger>
          <TabsTrigger value="business">Business Intelligence</TabsTrigger>
          <TabsTrigger value="health">System Health</TabsTrigger>
        </TabsList>

        <TabsContent value="performance" className="space-y-6">
          {/* Key Performance Indicators */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {keyMetrics.slice(3).map((metric, index) => (
              <Card key={index}>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">{metric.name}</CardTitle>
                  <Activity className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">
                    {metric.name === "Response Time" && `${metric.value}ms`}
                    {metric.name === "Error Rate" && `${metric.value}%`}
                    {metric.name === "Uptime" && `${metric.value}%`}
                    {metric.name !== "Response Time" && metric.name !== "Error Rate" && metric.name !== "Uptime" && metric.value.toLocaleString()}
                  </div>
                  <p className={`text-xs flex items-center ${getChangeColor(metric.changeType)}`}>
                    {getChangeIcon(metric.changeType)}
                    <span className="ml-1">
                      {metric.change > 0 ? "+" : ""}{metric.change}% {metric.period}
                    </span>
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* Performance Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Response Time Trends</CardTitle>
                <CardDescription>
                  Average API response times over time
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="h-64 flex items-center justify-center border-2 border-dashed rounded-lg">
                  <div className="text-center">
                    <Activity className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                    <p className="text-muted-foreground">Response Time Chart</p>
                    <p className="text-sm text-muted-foreground mt-2">
                      Interactive chart showing response time trends
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Error Rate Analysis</CardTitle>
                <CardDescription>
                  System error rates and patterns
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="h-64 flex items-center justify-center border-2 border-dashed rounded-lg">
                  <div className="text-center">
                    <BarChart3 className="h-12 w-12 text-muted-foreground mx-auto mb-4" />
                    <p className="text-muted-foreground">Error Rate Chart</p>
                    <p className="text-sm text-muted-foreground mt-2">
                      Error distribution by endpoint and time
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Resource Utilization */}
          <Card>
            <CardHeader>
              <CardTitle>Resource Utilization</CardTitle>
              <CardDescription>
                CPU, memory, and storage usage across all services
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="text-center p-6 border rounded-lg">
                  <Server className="h-8 w-8 text-blue-500 mx-auto mb-3" />
                  <div className="text-2xl font-bold">2.3 GHz</div>
                  <p className="text-sm text-muted-foreground">CPU Usage</p>
                  <div className="mt-2">
                    <div className="w-full bg-muted rounded-full h-2">
                      <div className="bg-blue-500 h-2 rounded-full" style={{ width: "67%" }} />
                    </div>
                    <p className="text-xs text-muted-foreground mt-1">67% utilized</p>
                  </div>
                </div>
                <div className="text-center p-6 border rounded-lg">
                  <Database className="h-8 w-8 text-green-500 mx-auto mb-3" />
                  <div className="text-2xl font-bold">3.2 GB</div>
                  <p className="text-sm text-muted-foreground">Memory Usage</p>
                  <div className="mt-2">
                    <div className="w-full bg-muted rounded-full h-2">
                      <div className="bg-green-500 h-2 rounded-full" style={{ width: "80%" }} />
                    </div>
                    <p className="text-xs text-muted-foreground mt-1">80% utilized</p>
                  </div>
                </div>
                <div className="text-center p-6 border rounded-lg">
                  <Network className="h-8 w-8 text-purple-500 mx-auto mb-3" />
                  <div className="text-2xl font-bold">45 Mbps</div>
                  <p className="text-sm text-muted-foreground">Network I/O</p>
                  <div className="mt-2">
                    <div className="w-full bg-muted rounded-full h-2">
                      <div className="bg-purple-500 h-2 rounded-full" style={{ width: "45%" }} />
                    </div>
                    <p className="text-xs text-muted-foreground mt-1">45% utilized</p>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="users" className="space-y-6">
          {/* User Analytics Overview */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {keyMetrics.slice(0, 3).map((metric, index) => (
              <Card key={index}>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">{metric.name}</CardTitle>
                  <Users className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{metric.value.toLocaleString()}</div>
                  <p className={`text-xs flex items-center ${getChangeColor(metric.changeType)}`}>
                    {getChangeIcon(metric.changeType)}
                    <span className="ml-1">
                      {metric.change > 0 ? "+" : ""}{metric.change}% {metric.period}
                    </span>
                  </p>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* User Behavior Analytics */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>User Retention & Churn</CardTitle>
                <CardDescription>
                  User lifecycle and engagement metrics
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Retention Rate (30d)</span>
                    <div className="text-right">
                      <div className="text-lg font-bold text-green-600">
                        {userAnalytics.retentionRate}%
                      </div>
                      <p className="text-xs text-muted-foreground">
                        +2.1% vs last month
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Churn Rate</span>
                    <div className="text-right">
                      <div className="text-lg font-bold text-red-600">
                        {userAnalytics.churnRate}%
                      </div>
                      <p className="text-xs text-muted-foreground">
                        -0.3% vs last month
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm">User Growth Rate</span>
                    <div className="text-right">
                      <div className="text-lg font-bold text-blue-600">
                        +{userAnalytics.userGrowth}%
                      </div>
                      <p className="text-xs text-muted-foreground">
                        Monthly growth
                      </p>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>User Activity Distribution</CardTitle>
                <CardDescription>
                  User engagement patterns and geographic data
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Daily Active Users</span>
                    <Badge className="bg-green-500">
                      {Math.round(userAnalytics.activeUsers * 0.6).toLocaleString()}
                    </Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Weekly Active Users</span>
                    <Badge className="bg-blue-500">
                      {userAnalytics.activeUsers.toLocaleString()}
                    </Badge>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Monthly Active Users</span>
                    <Badge className="bg-purple-500">
                      {userAnalytics.totalUsers.toLocaleString()}
                    </Badge>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="business" className="space-y-6">
          {/* Business Metrics Overview */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Revenue</CardTitle>
                <DollarSign className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  ${businessMetrics.totalRevenue.toLocaleString()}
                </div>
                <p className="text-xs text-muted-foreground">
                  +18.7% vs last month
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">ARPU</CardTitle>
                <Target className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  ${businessMetrics.averageRevenuePerUser}
                </div>
                <p className="text-xs text-muted-foreground">
                  Average revenue per user
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Credit Economy</CardTitle>
                <Zap className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">
                  {(businessMetrics.creditConsumption / businessMetrics.creditPurchases * 100).toFixed(1)}%
                </div>
                <p className="text-xs text-muted-foreground">
                  Credit utilization rate
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Revenue Analytics */}
          <Card>
            <CardHeader>
              <CardTitle>Revenue Analytics</CardTitle>
              <CardDescription>
                Credit sales, consumption patterns, and financial metrics
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-4">
                  <h4 className="font-medium">Credit Metrics</h4>
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Credits Sold</span>
                      <div className="text-right">
                        <div className="font-bold">{businessMetrics.creditPurchases.toLocaleString()}</div>
                        <p className="text-xs text-muted-foreground">Total credits purchased</p>
                      </div>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Credits Consumed</span>
                      <div className="text-right">
                        <div className="font-bold">{businessMetrics.creditConsumption.toLocaleString()}</div>
                        <p className="text-xs text-muted-foreground">Credits used by users</p>
                      </div>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Available Credits</span>
                      <div className="text-right">
                        <div className="font-bold text-green-600">
                          {(businessMetrics.creditPurchases - businessMetrics.creditConsumption).toLocaleString()}
                        </div>
                        <p className="text-xs text-muted-foreground">Remaining in system</p>
                      </div>
                    </div>
                  </div>
                </div>
                <div className="space-y-4">
                  <h4 className="font-medium">Subscription Metrics</h4>
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Monthly Recurring Revenue</span>
                      <div className="text-right">
                        <div className="font-bold">${businessMetrics.subscriptionValue.toLocaleString()}</div>
                        <p className="text-xs text-muted-foreground">MRR from subscriptions</p>
                      </div>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Customer Lifetime Value</span>
                      <div className="text-right">
                        <div className="font-bold">$127.50</div>
                        <p className="text-xs text-muted-foreground">Average CLV</p>
                      </div>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-sm">Conversion Rate</span>
                      <div className="text-right">
                        <div className="font-bold text-green-600">24.5%</div>
                        <p className="text-xs text-muted-foreground">Free to paid conversion</p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="health" className="space-y-6">
          {/* System Health Overview */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Service Status</CardTitle>
                <Server className="h-4 w-4 text-green-600" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-green-600">All Healthy</div>
                <p className="text-xs text-muted-foreground">
                  12/12 services operational
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Database Health</CardTitle>
                <Database className="h-4 w-4 text-green-600" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-green-600">Optimal</div>
                <p className="text-xs text-muted-foreground">
                  Query performance: 98.5%
                </p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">External APIs</CardTitle>
                <Network className="h-4 w-4 text-green-600" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-green-600">All Active</div>
                <p className="text-xs text-muted-foreground">
                  8/8 APIs responding
                </p>
              </CardContent>
            </Card>
          </div>

          {/* Service Status Grid */}
          <Card>
            <CardHeader>
              <CardTitle>Microservice Health</CardTitle>
              <CardDescription>
                Real-time status of all system services
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {[
                  { name: "Authentication Service", status: "healthy", uptime: "99.9%" },
                  { name: "DCS Engine", status: "healthy", uptime: "99.8%" },
                  { name: "Credit System", status: "healthy", uptime: "100%" },
                  { name: "Payment Gateway", status: "healthy", uptime: "99.7%" },
                  { name: "File Storage", status: "healthy", uptime: "99.9%" },
                  { name: "Email Service", status: "healthy", uptime: "99.6%" },
                  { name: "Analytics Engine", status: "healthy", uptime: "99.8%" },
                  { name: "SSE Manager", status: "healthy", uptime: "99.9%" },
                  { name: "Rate Limiter", status: "healthy", uptime: "100%" },
                ].map((service, index) => (
                  <div key={index} className="p-4 border rounded-lg">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-sm font-medium">{service.name}</span>
                      <Badge className="bg-green-500">Healthy</Badge>
                    </div>
                    <p className="text-xs text-muted-foreground">
                      Uptime: {service.uptime}
                    </p>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* SLA Monitoring */}
          <Card>
            <CardHeader>
              <CardTitle>SLA Compliance</CardTitle>
              <CardDescription>
                Service level agreement compliance tracking
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="text-center">
                  <div className="text-3xl font-bold text-green-600">99.8%</div>
                  <p className="text-sm text-muted-foreground">Uptime SLA</p>
                  <p className="text-xs text-muted-foreground">Target: 99.5%</p>
                </div>
                <div className="text-center">
                  <div className="text-3xl font-bold text-green-600">245ms</div>
                  <p className="text-sm text-muted-foreground">Response Time</p>
                  <p className="text-xs text-muted-foreground">Target: &lt; 500ms</p>
                </div>
                <div className="text-center">
                  <div className="text-3xl font-bold text-green-600">0.12%</div>
                  <p className="text-sm text-muted-foreground">Error Rate</p>
                  <p className="text-xs text-muted-foreground">Target: &lt; 1%</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
}
