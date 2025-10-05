"use client";

import React from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import Link from "next/link";
import {
  Users,
  Shield,
  Settings,
  Lock,
  BarChart3,
  Activity,
  AlertTriangle,
  CheckCircle,
  Clock,
  TrendingUp,
} from "lucide-react";
import PageTitle from "@/components/common/PageTitle";

export default function AdminDashboard() {
  // Mock data for demonstration - in real app this would come from API
  const systemStats = {
    totalUsers: 1247,
    activeUsers: 892,
    recentRegistrations: 45,
    totalCreditsIssued: 245000,
    creditsConsumed: 187500,
    apiCallsToday: 15420,
    errorRate: 0.12,
    systemHealth: "healthy",
  };

  const quickActions = [
    {
      title: "User Management",
      description: "Manage users, permissions, and accounts",
      href: "/admin/user-management",
      icon: <Users className="h-5 w-5" />,
      color: "bg-blue-500",
    },
    {
      title: "Security Management",
      description: "Monitor threats and manage security",
      href: "/admin/security-management",
      icon: <Shield className="h-5 w-5" />,
      color: "bg-red-500",
    },
    {
      title: "System Settings",
      description: "Configure global system parameters",
      href: "/admin/system-settings",
      icon: <Settings className="h-5 w-5" />,
      color: "bg-gray-500",
    },
    {
      title: "Privacy & Compliance",
      description: "Manage data privacy and compliance",
      href: "/admin/privacy-compliance",
      icon: <Lock className="h-5 w-5" />,
      color: "bg-green-500",
    },
    {
      title: "System Analytics",
      description: "View performance and usage analytics",
      href: "/admin/system-analytics",
      icon: <BarChart3 className="h-5 w-5" />,
      color: "bg-purple-500",
    },
  ];

  const recentActivities = [
    { action: "New user registration", user: "john.doe@example.com", time: "2 minutes ago" },
    { action: "Credit pack purchased", user: "jane.smith@example.com", time: "5 minutes ago" },
    { action: "Failed login attempt", user: "suspicious@example.com", time: "8 minutes ago" },
    { action: "System backup completed", user: "System", time: "1 hour ago" },
    { action: "API rate limit exceeded", user: "user123@example.com", time: "2 hours ago" },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <PageTitle
        subtitle="Administrative command center for user and system management"
      >
        Admin Dashboard
      </PageTitle>

      {/* System Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Users</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{systemStats.totalUsers.toLocaleString()}</div>
            <p className="text-xs text-muted-foreground">
              <span className="text-green-600">+{systemStats.activeUsers}</span> active users
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Credit System</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{systemStats.creditsConsumed.toLocaleString()}</div>
            <p className="text-xs text-muted-foreground">
              {systemStats.totalCreditsIssued.toLocaleString()} total issued
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">API Usage</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{systemStats.apiCallsToday.toLocaleString()}</div>
            <p className="text-xs text-muted-foreground">
              {systemStats.errorRate}% error rate
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">System Health</CardTitle>
            <CheckCircle className="h-4 w-4 text-green-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">Healthy</div>
            <p className="text-xs text-muted-foreground">
              All systems operational
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Quick Actions */}
      <Card>
        <CardHeader>
          <CardTitle>Quick Actions</CardTitle>
          <CardDescription>
            Access key administrative functions
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {quickActions.map((action) => (
              <Link key={action.title} href={action.href}>
                <Card className="cursor-pointer hover:shadow-md transition-shadow">
                  <CardContent className="p-4">
                    <div className="flex items-center space-x-3">
                      <div className={`p-2 rounded-lg text-white ${action.color}`}>
                        {action.icon}
                      </div>
                      <div>
                        <h3 className="font-medium">{action.title}</h3>
                        <p className="text-sm text-muted-foreground">
                          {action.description}
                        </p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </Link>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Recent Activities */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Activities</CardTitle>
          <CardDescription>
            Latest system events and user activities
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {recentActivities.map((activity, index) => (
              <div key={index} className="flex items-center justify-between p-3 rounded-lg border">
                <div className="flex items-center space-x-3">
                  <div className="p-2 bg-muted rounded-full">
                    {activity.action.includes("Failed") || activity.action.includes("rate limit") ? (
                      <AlertTriangle className="h-4 w-4 text-red-500" />
                    ) : activity.action.includes("registration") || activity.action.includes("purchased") ? (
                      <CheckCircle className="h-4 w-4 text-green-500" />
                    ) : (
                      <Clock className="h-4 w-4 text-blue-500" />
                    )}
                  </div>
                  <div>
                    <p className="font-medium">{activity.action}</p>
                    <p className="text-sm text-muted-foreground">{activity.user}</p>
                  </div>
                </div>
                <Badge variant="outline">{activity.time}</Badge>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
