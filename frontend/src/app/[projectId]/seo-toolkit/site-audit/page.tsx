"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { useProjectId, useRouteParams } from "@/lib/useRouteParams";
import { useLatestScanSummary, useRecentScans, useLatestDCSIssues, useCoreWebVitals, useVirtualizedIssues } from "@/hooks/useApi";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { 
  Search, 
  Calendar, 
  Download, 
  Settings, 
  AlertTriangle, 
  Clock, 
  CheckCircle, 
  XCircle,
  Eye,
  TrendingUp,
  Zap,
  Brain
} from "lucide-react";
import { useRouter } from "next/navigation";

const SiteAudit = () => {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = useProjectId() || 0;
  const router = useRouter();
  const [selectedTab, setSelectedTab] = useState("issues");

  // Fetch latest DCS summary and recent scans
  const { data: summary } = useLatestScanSummary(projectIdNum);
  const { data: recentScans } = useRecentScans(projectIdNum);
  const { data: latestIssues } = useLatestDCSIssues(projectIdNum);
  const { data: cwv } = useCoreWebVitals(projectIdNum);
  // Fallback virtualized issues when DB issues list is empty
  const activeScanId = summary?.scan_id ? String(summary.scan_id) : '';
  const { data: virtIssues } = useVirtualizedIssues(activeScanId, projectIdNum, { page_size: 10, sort_by: 'severity', sort_order: 'desc' });
  // Narrow Core Web Vitals shape locally to avoid '{}' property errors
  type CoreWebVitals = {
    lcp_seconds?: number;
    fid_ms?: number;
    cls_score?: number;
    category?: { lcp?: string; fid?: string; cls?: string };
  };
  const cwvSafe: CoreWebVitals = (cwv ?? {}) as CoreWebVitals;

  const dcsScore = Number(summary?.dcs_scores?.overall_score || 0);
  const lastScan = Array.isArray((recentScans as { scans?: Array<{ created_at?: string; completed_at?: string }> } | undefined)?.scans)
    ? (recentScans as { scans: Array<{ created_at?: string; completed_at?: string }> }).scans[0]
    : undefined;
  const lastCrawl = {
    date: lastScan?.created_at ? new Date(lastScan.created_at).toLocaleString() : "—",
    pages: summary?.pages_analyzed || 0,
    duration: lastScan?.completed_at && lastScan?.created_at 
      ? `${Math.round((new Date(lastScan.completed_at).getTime() - new Date(lastScan.created_at).getTime()) / 60000)} minutes`
      : "—"
  };

  const issuesSummary = {
    critical: summary?.critical_issues || 0,
    warnings: Math.max(0, (summary?.total_issues || 0) - (summary?.critical_issues || 0)),
    notices: 0,
    fixed: 0,
  };

  const getDCSScoreColor = (score: number) => {
    if (score >= 90) return "text-emerald-400";
    if (score >= 70) return "text-yellow-400";  
    if (score >= 50) return "text-orange-400";
    return "text-red-400";
  };

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case "critical": return "bg-red-500/10 border-red-500/30 text-red-400";
      case "warning": return "bg-orange-500/10 border-orange-500/30 text-orange-400";
      case "notice": return "bg-blue-500/10 border-blue-500/30 text-blue-400";
      default: return "bg-gray-500/10 border-gray-500/30 text-gray-400";
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page Header */}
      <div className="px-1">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div>
            <PageTitle subtitle="Comprehensive technical SEO analysis and optimization recommendations">Site Audit</PageTitle>
          </div>
          
          <div className="flex gap-2">
            <Button variant="outline" className="glass-button">
              <Calendar size={16} className="mr-2" />
              Schedule Crawls
            </Button>
            <Button variant="outline" className="glass-button">
              <Download size={16} className="mr-2" />
              Export Report
            </Button>
            <Button className="bg-primary hover:bg-primary/90" onClick={() => router.push(`/${projectId}/dcs-acs/audit-dashboard`)}>
              <TrendingUp size={16} className="mr-2" />
              Start New Crawl
            </Button>
          </div>
        </div>
        <div className="mt-2 text-xs text-muted-foreground">
          <nav aria-label="Breadcrumbs" className="flex gap-1">
            <button className="underline-offset-2 hover:underline" onClick={() => router.push(`/${projectId}/dashboard`)}>Dashboard</button>
            <span>/</span>
            <button className="underline-offset-2 hover:underline" onClick={() => router.push(`/${projectId}/dcs-acs/audit-dashboard`)}>DCS & ACS</button>
            <span>/</span>
            <span aria-current="page">Site Audit</span>
          </nav>
        </div>
      </div>

      {/* DCS Score & Last Crawl Info */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card>
          <CardHeader className="text-center pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">DCS Score</CardTitle>
            <div className={`text-4xl font-bold ${getDCSScoreColor(dcsScore)}`}>
              {dcsScore}
            </div>
          </CardHeader>
          <CardContent className="text-center">
            {summary ? (
              <>
                <div className="flex items-center justify-center gap-1 text-sm">
                  <TrendingUp size={14} className="text-emerald-400" />
                  <span className="text-emerald-400">Trend: {String(summary?.dcs_scores?.trend || '—')}</span>
                </div>
                <p className="text-xs text-muted-foreground mt-1">Pages analyzed: {Number(summary?.pages_analyzed || 0).toLocaleString()}</p>
              </>
            ) : (
              <div className="space-y-2">
                <div className="h-4 w-24 bg-muted rounded mx-auto animate-pulse" />
                <div className="h-3 w-32 bg-muted/60 rounded mx-auto animate-pulse" />
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">Last Crawl</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {recentScans ? (
              <>
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">Completed:</span>
                  <span>{lastCrawl.date}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">Pages crawled:</span>
                  <span>{lastCrawl.pages.toLocaleString()}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-muted-foreground">Duration:</span>
                  <span>{lastCrawl.duration}</span>
                </div>
              </>
            ) : (
              <div className="space-y-2">
                <div className="h-4 w-full bg-muted rounded animate-pulse" />
                <div className="h-4 w-full bg-muted rounded animate-pulse" />
                <div className="h-4 w-full bg-muted rounded animate-pulse" />
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="glass-card border-white/10">
          <CardHeader className="pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">AI Insights</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              <Button 
                variant="outline" 
                size="sm" 
                className="w-full justify-start glass-button"
              >
                <Brain size={14} className="mr-2 text-primary" />
                Group by Root Cause
              </Button>
              <Button 
                variant="outline" 
                size="sm" 
                className="w-full justify-start glass-button"
              >
                <Zap size={14} className="mr-2 text-primary" />
                Prioritize by Impact
              </Button>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Issues Overview Cards */}
      <div className="grid grid-cols-4 gap-4">
        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="text-red-400">Critical Issues</CardDescription>
            <CardTitle className="text-2xl font-bold text-red-400">{issuesSummary.critical}</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground mb-3">High SEO impact - Fix immediately</p>
            <Button size="sm" variant="destructive" className="w-full">
              <XCircle size={14} className="mr-2" />
              Fix Critical Issues
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="text-orange-400">Warnings</CardDescription>
            <CardTitle className="text-2xl font-bold text-orange-400">{issuesSummary.warnings}</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground mb-3">Medium SEO impact - Address soon</p>
            <Button size="sm" variant="secondary" className="w-full">
              <AlertTriangle size={14} className="mr-2" />
              Review Warnings
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="text-blue-400">Notices</CardDescription>
            <CardTitle className="text-2xl font-bold text-blue-400">{issuesSummary.notices}</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground mb-3">Low impact - Optimization opportunities</p>
            <Button size="sm" variant="outline" className="w-full glass-button">
              <Clock size={14} className="mr-2" />
              View Notices
            </Button>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-2">
            <CardDescription className="text-green-400">Fixed Issues</CardDescription>
            <CardTitle className="text-2xl font-bold text-green-400">{issuesSummary.fixed}</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground mb-3">Recent improvements</p>
            <Button size="sm" variant="outline" className="w-full glass-button">
              <CheckCircle size={14} className="mr-2" />
              View History
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Main Content Tabs */}
      <Tabs value={selectedTab} onValueChange={setSelectedTab} className="space-y-4" aria-label="Site Audit sections">
        <div className="flex items-center justify-between">
          <TabsList className="glass-nav">
            <TabsTrigger value="issues" aria-label="Issues tab">Issues</TabsTrigger>
            <TabsTrigger value="schema" aria-label="Schema and ACS tab">Schema & ACS</TabsTrigger>
            <TabsTrigger value="performance" aria-label="Performance tab">Performance</TabsTrigger>
            <TabsTrigger value="history" aria-label="History tab">History</TabsTrigger>
          </TabsList>
          
          <div className="flex gap-2">
            <Select defaultValue="all">
              <SelectTrigger className="w-[150px] glass-button" aria-label="Filter issues by type">
                <SelectValue placeholder="Filter by type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Issues</SelectItem>
                <SelectItem value="critical">Critical Only</SelectItem>
                <SelectItem value="technical">Technical</SelectItem>
                <SelectItem value="content">Content</SelectItem>
              </SelectContent>
            </Select>
            
            <div className="relative">
              <Search aria-hidden size={16} className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground" />
              <Input 
                placeholder="Search issues..." 
                className="pl-10 w-[200px] glass-button" 
                aria-label="Search issues"
              />
            </div>
          </div>
        </div>

        <TabsContent value="issues" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                Critical Issues Requiring Immediate Attention
                <Badge variant="destructive">{
                  (() => {
                    const vIssues = ((virtIssues as { issues?: unknown[] } | undefined)?.issues) ?? [];
                    return (Array.isArray(latestIssues?.issues) && latestIssues!.issues.length > 0)
                      ? latestIssues!.issues.length
                      : vIssues.length;
                  })()
                }</Badge>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {!latestIssues && (
                  <div className="space-y-3" aria-label="Loading issues">
                    {Array.from({ length: 5 }).map((_, i) => (
                      <div key={i} className="h-12 w-full bg-muted rounded animate-pulse" />
                    ))}
                  </div>
                )}
                {(() => {
                  const vIssues = (((virtIssues as { issues?: Array<{
                    id: string | number;
                    name?: string;
                    title?: string;
                    pillar?: string;
                    severity?: string;
                    affected_pages_count?: number;
                  }>} | undefined)?.issues) ?? []);
                  const list = ((latestIssues?.issues && latestIssues.issues.length > 0) ? latestIssues.issues : vIssues).slice(0, 10) as Array<{
                    id: string | number;
                    name?: string;
                    title?: string;
                    pillar?: string;
                    severity?: string;
                    affected_pages_count?: number;
                  }>;
                  return list.map((iss) => {
                  const sev = String((iss as { severity?: string }).severity || '').toLowerCase();
                  const badgeClass = getSeverityColor(sev);
                  const affected = typeof (iss as { affected_pages_count?: unknown }).affected_pages_count === 'number' ? (iss as { affected_pages_count?: number }).affected_pages_count! : undefined;
                  return (
                    <div 
                      key={String(iss.id)} 
                      className="flex items-center gap-4 p-4 rounded-lg glass-button hover:bg-white/5 transition-colors"
                    >
                      <div className="w-12 h-12 flex items-center justify-center">
                        <div 
                          className="w-10 h-8 bg-primary/20 border border-primary/30 rounded"
                          title="Issue"
                        >
                          <Eye size={14} className="mx-auto mt-1 text-primary" />
                        </div>
                      </div>
                      
                      <div className="flex-1 min-w-0">
                        <h4 className="font-medium">
                          {iss.name || (iss as { title?: string }).title || `Issue ${String(iss.id)}`}
                        </h4>
                        <div className="flex items-center gap-2 mt-1">
                          <Badge variant="outline" className={badgeClass}>
                            {iss.pillar || 'Technical'}
                          </Badge>
                          {typeof affected === 'number' && (
                            <span className="text-sm text-muted-foreground">
                              {affected} pages affected
                            </span>
                          )}
                        </div>
                      </div>
                      
                      <div className="flex gap-2">
                        <Button variant="outline" size="sm" className="glass-button" onClick={() => router.push(`/${projectId}/seo-toolkit/SiteAudit`)} aria-label="View issue in Site Audit">
                          View
                        </Button>
                        <Button variant="ghost" size="sm" className="glass-button" aria-label="Settings">
                          <Settings size={14} />
                        </Button>
                      </div>
                    </div>
                  );
                  });
                })()}
                {(() => {
                  const vIssues = ((virtIssues as { issues?: unknown[] } | undefined)?.issues) ?? [];
                  return (Array.isArray(latestIssues?.issues) && latestIssues!.issues.length === 0 && vIssues.length === 0)
                    ? (<div className="text-sm text-muted-foreground">No issues found for the latest scan.</div>)
                    : null;
                })()}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="schema" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Schema & ACS Hub</CardTitle>
              <CardDescription>Analyze and improve your ACS score with structured data</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-8">
                <div className="text-6xl font-bold text-primary mb-2">4.2</div>
                <div className="text-muted-foreground mb-4">ACS Score out of 5.0</div>
                <Button className="bg-primary hover:bg-primary/90">
                  <Brain size={16} className="mr-2" />
                  Generate Schema
                </Button>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="performance" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Core Web Vitals</CardTitle>
              <CardDescription>Page speed and user experience metrics</CardDescription>
            </CardHeader>
            <CardContent>
              {cwvSafe ? (
                <div className="grid grid-cols-3 gap-6 text-center">
                  <div>
                    <div className={`text-2xl font-bold mb-1 ${String(cwvSafe.category?.lcp).includes('good') ? 'text-green-400' : String(cwvSafe.category?.lcp).includes('needs') ? 'text-orange-400' : 'text-red-400'}`}>{(cwvSafe.lcp_seconds ?? 0).toFixed(1)}s</div>
                    <div className="text-sm text-muted-foreground">LCP - {cwvSafe.category?.lcp || '—'}</div>
                  </div>
                  <div>
                    <div className={`text-2xl font-bold mb-1 ${String(cwvSafe.category?.fid).includes('good') ? 'text-green-400' : String(cwvSafe.category?.fid).includes('needs') ? 'text-orange-400' : 'text-red-400'}`}>{Math.round(cwvSafe.fid_ms ?? 0)}ms</div>
                    <div className="text-sm text-muted-foreground">FID - {cwvSafe.category?.fid || '—'}</div>
                  </div>
                  <div>
                    <div className={`text-2xl font-bold mb-1 ${String(cwvSafe.category?.cls).includes('good') ? 'text-green-400' : String(cwvSafe.category?.cls).includes('needs') ? 'text-orange-400' : 'text-red-400'}`}>{(cwvSafe.cls_score ?? 0).toFixed(2)}</div>
                    <div className="text-sm text-muted-foreground">CLS - {cwvSafe.category?.cls || '—'}</div>
                  </div>
                </div>
              ) : (
                <div className="text-sm text-muted-foreground">Loading Core Web Vitals…</div>
              )}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="history" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Audit History</CardTitle>
              <CardDescription>Track your progress over time</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-8 text-muted-foreground">
                Audit history timeline coming soon...
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default SiteAudit;