"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
// removed unused Badge import
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from "recharts";
import { Activity, Clock, Zap, Smartphone, Monitor, Paperclip } from "lucide-react";
import { useEvidenceDrawer } from "@/components/evidence/useEvidenceDrawer";
import { DataReuseChips } from "@/components/common/DataReuseChips";

const PerformanceHub = () => {
  const [timeRange, setTimeRange] = useState("7d");
  const { open } = useEvidenceDrawer();

  const coreWebVitals = {
    lcp: { value: 2.1, status: "good" },
    fid: { value: 45, status: "needs-improvement" },
    cls: { value: 0.08, status: "good" },
    overallScore: 78
  };

  const performanceData = [
    { date: "Jan 1", desktop: 85, mobile: 72 },
    { date: "Jan 2", desktop: 87, mobile: 74 },
    { date: "Jan 3", desktop: 83, mobile: 71 },
    { date: "Jan 4", desktop: 89, mobile: 76 },
    { date: "Jan 5", desktop: 91, mobile: 78 },
    { date: "Jan 6", desktop: 88, mobile: 75 },
    { date: "Jan 7", desktop: 90, mobile: 77 }
  ];

  const getStatusColor = (status: string) => {
    switch (status) {
      case "good": return "text-green-400";
      case "needs-improvement": return "text-orange-400";
      case "poor": return "text-red-400";
      default: return "text-muted-foreground";
    }
  };

  const getStatusBackground = (status: string) => {
    switch (status) {
      case "good": return "bg-green-500/10 border-green-500/30";
      case "needs-improvement": return "bg-orange-500/10 border-orange-500/30";
      case "poor": return "bg-red-500/10 border-red-500/30";
      default: return "bg-gray-500/10 border-gray-500/30";
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="glass-card p-6 rounded-xl">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <PageTitle subtitle="Monitor your website's performance and Core Web Vitals">Performance Hub</PageTitle>
          </div>
          <div className="flex gap-2">
            <Select value={timeRange} onValueChange={setTimeRange}>
              <SelectTrigger className="w-32 glass-button" aria-label="Select time range">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="7d">7 days</SelectItem>
                <SelectItem value="30d">30 days</SelectItem>
                <SelectItem value="90d">90 days</SelectItem>
              </SelectContent>
            </Select>
            <Button variant="outline" className="glass-button" aria-label="Generate performance report">
              Generate Report
            </Button>
            <Button
              variant="secondary"
              className="glass-button"
              aria-label="Attach evidence"
              onClick={() => {
                const now = new Date();
                open([
                  { id: "ph-1", title: "PSI: Mobile Performance (90d)", source: "PSI", timestamp: new Date(now.getTime() - 50*60*1000).toISOString(), ttlMinutes: 70 },
                  { id: "ph-2", title: "CLS spikes detected on /product/*", source: "Crawl", timestamp: new Date(now.getTime() - 5*60*60*1000).toISOString(), ttlMinutes: 20 },
                  { id: "ph-3", title: "LCP element candidate screenshot", source: "PSI", timestamp: new Date(now.getTime() - 24*60*60*1000).toISOString(), ttlMinutes: 0 },
                ], {
                  title: "Attach Performance Evidence",
                  description: "Attach PSI snapshots and recent audit findings to notes or reports.",
                });
              }}
            >
              <Paperclip className="h-4 w-4 mr-2" /> Attach Evidence
            </Button>
          </div>
        </div>
      </div>

      {/* Data Reuse Chips: show cached data TTLs */}
      <div className="glass-card p-4 rounded-xl">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm text-muted-foreground">Data freshness</span>
          <span className="text-xs text-muted-foreground">Cached sources</span>
        </div>
        <DataReuseChips
          items={[
            { id: "psi", label: "PSI snapshot", ttlMinutes: 70, onRefresh: () => console.log("refresh PSI") },
            { id: "gsc", label: "GSC metrics (7d)", ttlMinutes: 120, onRefresh: () => console.log("refresh GSC") },
            { id: "crawl", label: "Crawl issues", ttlMinutes: 15, onRefresh: () => console.log("refresh Crawl") },
          ]}
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className={`glass-card p-6 ${getStatusBackground(coreWebVitals.overallScore >= 80 ? "good" : "needs-improvement")}`}>
          <div className="flex items-center gap-3 mb-4">
            <Activity className="text-primary" size={24} />
            <div>
              <div className="text-2xl font-bold">{coreWebVitals.overallScore}/100</div>
              <div className="text-sm font-medium">Overall Score</div>
            </div>
          </div>
          <Progress value={coreWebVitals.overallScore} className="h-2" />
        </Card>

        <Card className={`glass-card p-6 ${getStatusBackground(coreWebVitals.lcp.status)}`}>
          <div className="flex items-center gap-3 mb-2">
            <Clock className={getStatusColor(coreWebVitals.lcp.status)} size={20} />
            <span className="font-semibold">LCP</span>
          </div>
          <div className="text-2xl font-bold mb-1">{coreWebVitals.lcp.value}s</div>
          <div className="text-sm text-muted-foreground">Largest Contentful Paint</div>
        </Card>

        <Card className={`glass-card p-6 ${getStatusBackground(coreWebVitals.fid.status)}`}>
          <div className="flex items-center gap-3 mb-2">
            <Zap className={getStatusColor(coreWebVitals.fid.status)} size={20} />
            <span className="font-semibold">FID</span>
          </div>
          <div className="text-2xl font-bold mb-1">{coreWebVitals.fid.value}ms</div>
          <div className="text-sm text-muted-foreground">First Input Delay</div>
        </Card>

        <Card className={`glass-card p-6 ${getStatusBackground(coreWebVitals.cls.status)}`}>
          <div className="flex items-center gap-3 mb-2">
            <Activity className={getStatusColor(coreWebVitals.cls.status)} size={20} />
            <span className="font-semibold">CLS</span>
          </div>
          <div className="text-2xl font-bold mb-1">{coreWebVitals.cls.value}</div>
          <div className="text-sm text-muted-foreground">Cumulative Layout Shift</div>
        </Card>
      </div>

      <Card className="glass-card p-6">
        <h3 className="text-xl font-semibold mb-4">Performance Trend</h3>
        <div className="h-64">
          {performanceData.length === 0 ? (
            <div className="h-full w-full flex items-center justify-center text-sm text-muted-foreground">No performance data.</div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={performanceData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
                <XAxis dataKey="date" stroke="rgba(255,255,255,0.5)" />
                <YAxis stroke="rgba(255,255,255,0.5)" domain={[60, 100]} />
                <Tooltip />
                <Area type="monotone" dataKey="desktop" stackId="1" stroke="hsl(var(--primary))" fill="hsl(var(--primary))" fillOpacity={0.3} />
                <Area type="monotone" dataKey="mobile" stackId="1" stroke="hsl(var(--secondary))" fill="hsl(var(--secondary))" fillOpacity={0.3} />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </div>
        <div className="flex items-center gap-4 mt-4">
          <div className="flex items-center gap-2">
            <Monitor size={16} className="text-primary" />
            <span className="text-sm">Desktop</span>
          </div>
          <div className="flex items-center gap-2">
            <Smartphone size={16} className="text-secondary" />
            <span className="text-sm">Mobile</span>
          </div>
        </div>
      </Card>
    </div>
  );
};

export default PerformanceHub;
