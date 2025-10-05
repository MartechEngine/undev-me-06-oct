"use client";

import React, { useEffect, useMemo, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { useToast } from "@/components/ui/use-toast";
import { 
  FileText, 
  Plus, 
  Eye,
  Edit,
  Trash2,
  Search,
  Share,
  Filter,
  TrendingUp,
  BarChart3,
  Activity,
  Globe,
  Target,
  Download,
  Copy,
} from "lucide-react";
import { Paperclip, RefreshCcw, Loader2 } from "lucide-react";
import { useEvidenceDrawer } from "@/components/evidence/useEvidenceDrawer";
import { getIds, setIds, clearIds } from "@/components/evidence/storage";
import { useReportingSummary, useUserReportsList, useLatestScanSummary } from "@/hooks/useApi";
import Link from "next/link";
import { useRouteParams } from "@/lib/useRouteParams";
import { api } from "@/lib/api";

const MyReports = () => {
  const [selectedTab, setSelectedTab] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");
  const { open } = useEvidenceDrawer();
  const { toast } = useToast();
  const [reportEvidenceCount, setReportEvidenceCount] = useState(0);
  const [perReportCounts, setPerReportCounts] = useState<Record<number, number>>({});
  const reporting = useReportingSummary();
  const [page, setPage] = useState(1);
  const pageSize = 12;
  const reportsList = useUserReportsList(page, pageSize);
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = useMemo(() => Number(projectId), [projectId]);
  const latestSummary = useLatestScanSummary(projectIdNum || 0);
  const [isFetchingEvidence, setIsFetchingEvidence] = useState(false);
  const [fetchingReportId, setFetchingReportId] = useState<number | null>(null);
  const [exportOpen, setExportOpen] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [exportLinks, setExportLinks] = useState<Array<{ id: string; url: string; title?: string }>>([]);

  useEffect(() => {
    const key = "report:evidence:my-reports";
    const ids = getIds(key);
    setReportEvidenceCount(ids.length);
  }, []);

  

  // Mock data for reports
  const reports = useMemo(() => [
    {
      id: 1,
      name: "Monthly SEO Performance",
      type: "SEO Dashboard", 
      status: "Published",
      lastUpdated: "2 hours ago",
      views: 247,
      shared: true,
      thumbnail: "📊"
    },
    {
      id: 2,
      name: "Competitor Analysis Q1",
      type: "Competitive Report",
      status: "Draft", 
      lastUpdated: "1 day ago",
      views: 12,
      shared: false,
      thumbnail: "🎯"
    },
    {
      id: 3,
      name: "Technical SEO Audit",
      type: "Audit Report",
      status: "Published",
      lastUpdated: "3 days ago", 
      views: 89,
      shared: true,
      thumbnail: "🔧"
    },
    {
      id: 4,
      name: "Content Performance Q4",
      type: "Content Analytics",
      status: "Scheduled",
      lastUpdated: "1 week ago",
      views: 156,
      shared: false,
      thumbnail: "📝"
    },
    {
      id: 5,
      name: "Keyword Rankings Report",
      type: "Ranking Report", 
      status: "Published",
      lastUpdated: "2 days ago",
      views: 324,
      shared: true,
      thumbnail: "📈"
    }
  ], []);

  // Initialize per-report badge counts (placed after 'reports' declaration)
  useEffect(() => {
    try {
      const next: Record<number, number> = {};
      reports.forEach(r => {
        const key = `report:evidence:${r.id}`;
        const ids = JSON.parse(localStorage.getItem(key) || "[]");
        next[r.id] = Array.isArray(ids) ? ids.length : 0;
      });
      setPerReportCounts(next);
    } catch {
      setPerReportCounts({});
    }
  }, [reports]);

  const recentActivity = [
    { action: "Report generated", report: "Monthly SEO Performance", time: "2 hours ago" },
    { action: "Report shared", report: "Technical SEO Audit", time: "1 day ago" },
    { action: "Template used", report: "Client Dashboard Template", time: "2 days ago" },
    { action: "Report scheduled", report: "Weekly Rankings", time: "3 days ago" },
  ];

  const widgets = [
    { name: "Keyword Rankings", icon: TrendingUp, category: "SEO", description: "Track keyword position changes" },
    { name: "Traffic Overview", icon: BarChart3, category: "Analytics", description: "Website traffic metrics" },
    { name: "Backlink Growth", icon: Globe, category: "SEO", description: "Monitor link acquisition" },
    { name: "Content Performance", icon: FileText, category: "Content", description: "Top performing pages" },
    { name: "Core Web Vitals", icon: Activity, category: "Technical", description: "Site speed metrics" },
    { name: "Competitor Analysis", icon: Target, category: "Research", description: "Competitive insights" },
  ];

  const getStatusColor = (status: string) => {
    switch (status) {
      case "Published": return "bg-green-500/20 text-green-400";
      case "Draft": return "bg-yellow-500/20 text-yellow-400"; 
      case "Scheduled": return "bg-blue-500/20 text-blue-400";
      default: return "bg-gray-500/20 text-gray-400";
    }
  };

  const filteredReports = reports.filter(report => 
    report.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    report.type.toLowerCase().includes(searchQuery.toLowerCase())
  );

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="px-1">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <FileText className="h-8 w-8 text-primary" />
            <div>
              <PageTitle subtitle="Create, manage and share your SEO performance reports">My Reports</PageTitle>
            </div>
          </div>
          
          <div className="flex gap-2">
            <Button
              variant="outline"
              className="glass-button"
              onClick={async () => {
                setIsFetchingEvidence(true);
                try {
                  const key = "report:evidence:my-reports";
                  const preselected = getIds(key);
                  const scanId = String(latestSummary.data?.scan_id || latestSummary.data?.scanId || "");
                  let evidenceItems: Array<{ id: string; title: string; source: string; url?: string; timestamp: string; ttlMinutes?: number }> = [];
                  if (projectIdNum && scanId && scanId !== "not_found") {
                    try {
                      const resp = await api.artifacts.getScanManifest(projectIdNum, scanId, { ttl_seconds: 600 });
                      const manifest = resp.data as import("@/lib/api").EvidenceManifest;
                      evidenceItems = (manifest?.evidence || []).map((e) => {
                        const expiresAt = e.expires_at ? new Date(e.expires_at).getTime() : undefined;
                        const ttlMinutes = expiresAt ? Math.max(1, Math.round((expiresAt - Date.now()) / 60000)) : undefined;
                        return {
                          id: String(e.id),
                          title: e.title || "Evidence",
                          source: e.source || (e.provider ? String(e.provider) : "Artifact"),
                          url: e.signed_url || e.url,
                          timestamp: new Date().toISOString(),
                          ttlMinutes,
                        };
                      });
                    } catch {
                      // Non-fatal; fall back to mock items below
                    }
                  }
                  if (evidenceItems.length === 0) {
                    evidenceItems = [
                      { id: "monthly-scan", title: "Monthly SEO scan summary", source: "Audit", timestamp: new Date().toISOString(), ttlMinutes: 120 },
                      { id: "gsc-7d", title: "GSC 7d performance", source: "GSC", timestamp: new Date().toISOString(), ttlMinutes: 180 },
                      { id: "top-pages", title: "Top pages report", source: "Analytics", timestamp: new Date().toISOString(), ttlMinutes: 240 },
                    ];
                    if (!scanId) {
                      toast({ title: "No recent scan", description: "Run a scan to fetch live evidence.", variant: "destructive" });
                    }
                  }
                  open(
                    evidenceItems,
                    { 
                      title: "Attach Evidence to Report", 
                      description: "Select items to include in the Evidence Appendix.",
                      preselectIds: preselected,
                      onAttach: (selected) => {
                        const ids = selected.map(s => s.id);
                        setIds(key, ids);
                        setReportEvidenceCount(selected.length);
                        toast({
                          title: "Evidence attached",
                          description: `Added ${selected.length} item(s) to report.`,
                        });
                      }
                    }
                  );
                } finally {
                  setIsFetchingEvidence(false);
                }
              }}
              disabled={isFetchingEvidence}
            >
              {isFetchingEvidence ? (
                <>
                  <Loader2 size={16} className="mr-2 animate-spin" /> Loading Evidence
                </>
              ) : (
                <>
                  <Paperclip size={16} className="mr-2" /> Attach Evidence
                  {reportEvidenceCount > 0 && (
                    <Badge variant="secondary" className="ml-2">{reportEvidenceCount}</Badge>
                  )}
                </>
              )}
            </Button>
            <Button
              variant="outline"
              className="glass-button"
              disabled={reportEvidenceCount === 0 || exporting}
              onClick={async () => {
                setExporting(true);
                try {
                  const key = "report:evidence:my-reports";
                  const selectedIds = getIds(key);
                  if (!Array.isArray(selectedIds) || selectedIds.length === 0) {
                    toast({ title: "No evidence selected", description: "Attach evidence before exporting.", variant: "destructive" });
                    return;
                  }
                  const scanId = String(latestSummary.data?.scan_id || latestSummary.data?.scanId || "");
                  let manifestItems: Array<import("@/lib/api").EvidenceItem> = [];
                  if (projectIdNum && scanId && scanId !== "not_found") {
                    try {
                      const resp = await api.artifacts.getScanManifest(projectIdNum, scanId, { ttl_seconds: 600 });
                      const manifest = resp.data as import("@/lib/api").EvidenceManifest;
                      manifestItems = (manifest?.evidence || []) as Array<import("@/lib/api").EvidenceItem>;
                    } catch {
                      // ignore, will fallback
                    }
                  }
                  const links: Array<{ id: string; url: string; title?: string }> = [];
                  for (const id of selectedIds as string[]) {
                    const found = manifestItems.find((m) => String(m.id) === String(id));
                    // Prefer fresh signed_url if present
                    if (found?.signed_url) {
                      // If the link is near expiry, we may still use; backend TTL was 10m
                      links.push({ id: String(id), url: found.signed_url, title: found.title });
                      continue;
                    }
                    // Attempt asset library signed URL if id looks like an asset id
                    try {
                      // First try generic asset library signed url with string id
                      const s = await api.assetLibrary.getSignedUrl(String(id), 600);
                      if (s?.data?.url) {
                        links.push({ id: String(id), url: s.data.url });
                        continue;
                      }
                    } catch {
                      // ignore
                    }
                    // Attempt project asset signed URL (numeric id)
                    const asNum = Number(id);
                    if (!Number.isNaN(asNum) && projectIdNum) {
                      try {
                        const s2 = await api.artifacts.getAssetSignedUrl(projectIdNum, asNum, 600);
                        if (s2?.data?.signed_url) {
                          links.push({ id: String(id), url: s2.data.signed_url });
                          continue;
                        }
                      } catch {
                        // ignore
                      }
                    }
                    // Fallback to original URL if present in manifest
                    if (found?.url) {
                      links.push({ id: String(id), url: found.url, title: found.title });
                    }
                  }
                  if (links.length === 0) {
                    toast({ title: "No exportable links", description: "Could not resolve signed URLs for the selected evidence.", variant: "destructive" });
                    return;
                  }
                  setExportLinks(links);
                  setExportOpen(true);
                } finally {
                  setExporting(false);
                }
              }}
              aria-label="Export Evidence"
            >
              {exporting ? (
                <>
                  <Loader2 size={16} className="mr-2 animate-spin" /> Preparing Export
                </>
              ) : (
                <>
                  <Download size={16} className="mr-2" /> Export Evidence
                </>
              )}
            </Button>
            <Button
              variant="ghost"
              className="glass-button"
              onClick={() => {
                const key = "report:evidence:my-reports";
                clearIds(key);
                setReportEvidenceCount(0);
                toast({ title: "Evidence cleared", description: "Removed all items from header selection."});
              }}
            >
              Clear
            </Button>
            <Button variant="outline" className="glass-button" aria-label="Preview report in preview mode">
              <Eye size={16} className="mr-2" />
              Preview Mode
            </Button>
            <Button aria-label="Create new report">
              <Plus size={16} className="mr-2" />
              Create Report
            </Button>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Main Content */}
        <div className="lg:col-span-3 space-y-6">
          {/* Search and Filters */}
          <Card>
            <CardContent className="p-4">
              <div className="flex flex-col sm:flex-row gap-4">
                <div className="relative flex-1">
                  <Search size={16} className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground" />
                  <Input 
                    placeholder="Search reports..."
                    value={searchQuery}
                    onChange={(e) => setSearchQuery(e.target.value)}
                    className="pl-10 glass-button"
                    aria-label="Search reports"
                  />
                </div>
                <Select defaultValue="all">
                  <SelectTrigger className="w-[150px] glass-button" aria-label="Filter reports by type">
                    <SelectValue placeholder="Filter by type" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Types</SelectItem>
                    <SelectItem value="seo">SEO Reports</SelectItem>
                    <SelectItem value="content">Content Reports</SelectItem>
                    <SelectItem value="competitive">Competitive</SelectItem>
                  </SelectContent>
                </Select>
                <Button variant="outline" className="glass-button" aria-label="Show more filters">
                  <Filter size={16} className="mr-2" />
                  More Filters
                </Button>
              </div>
            </CardContent>
          </Card>

          <Tabs value={selectedTab} onValueChange={setSelectedTab} className="space-y-4" aria-label="Reports filter tabs">
            <TabsList className="glass-nav">
              <TabsTrigger value="all" aria-label="Show all reports">All Reports</TabsTrigger>
              <TabsTrigger value="published" aria-label="Show published reports">Published</TabsTrigger>
              <TabsTrigger value="drafts" aria-label="Show draft reports">Drafts</TabsTrigger>
              <TabsTrigger value="scheduled" aria-label="Show scheduled reports">Scheduled</TabsTrigger>
            </TabsList>

            <TabsContent value="all" className="space-y-4">
              {/* Live User Reports */}
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <div className="text-sm text-muted-foreground">Your reports</div>
                  <div className="flex items-center gap-2">
                    <Button variant="outline" size="sm" className="glass-button" disabled={page <= 1} onClick={() => setPage(p => Math.max(1, p - 1))} aria-label="Previous page">Prev</Button>
                    <Button variant="outline" size="sm" className="glass-button" disabled={(reportsList.data?.items.length || 0) < pageSize} onClick={() => setPage(p => p + 1)} aria-label="Next page">Next</Button>
                  </div>
                </div>
                {reportsList.isLoading ? (
                  <div className="text-sm text-muted-foreground">Loading reports...</div>
                ) : reportsList.data && reportsList.data.items.length > 0 ? (
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    {reportsList.data.items.map((r) => (
                      <Card key={r.id} className="hover:bg-white/5 transition-colors">
                        <CardHeader className="pb-3">
                          <div className="flex items-start justify-between">
                            <div>
                              <CardTitle className="text-lg">{r.name || `Report #${r.id}`}</CardTitle>
                              <CardDescription>Status: {r.status || 'unknown'}</CardDescription>
                            </div>
                            <Badge variant="outline">{r.updated_at ? new Date(r.updated_at).toLocaleString() : '—'}</Badge>
                          </div>
                        </CardHeader>
                        <CardContent>
                          <div className="flex gap-2">
                            <Button variant="ghost" size="sm" className="glass-button" asChild aria-label={`View report ${r.name || `#${r.id}`}`}>
                              <Link href={`./reports/${r.id}`}>View</Link>
                            </Button>
                            <Button variant="ghost" size="sm" className="glass-button" aria-label={`Share report ${r.name || `#${r.id}`}`}>Share</Button>
                            <Button variant="ghost" size="sm" className="glass-button text-red-400" aria-label={`Delete report ${r.name || `#${r.id}`}`}>Delete</Button>
                          </div>
                        </CardContent>
                      </Card>
                    ))}
                  </div>
                ) : (
                  <div className="text-sm text-muted-foreground">No reports yet. Create one to get started.</div>
                )}
              </div>

              {/* Legacy mock cards (fallback/demo) - hidden when live list has items */}
              {(!reportsList.data || reportsList.data.items.length === 0) && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {filteredReports.map((report) => (
                    <Card key={report.id} className="hover:bg-white/5 transition-colors">
                      <CardHeader className="pb-3">
                        <div className="flex items-start justify-between">
                          <div className="flex items-center gap-3">
                            <div className="text-2xl">{report.thumbnail}</div>
                            <div>
                              <CardTitle className="text-lg">{report.name}</CardTitle>
                              <CardDescription>{report.type}</CardDescription>
                            </div>
                          </div>
                          <Badge className={getStatusColor(report.status)}>
                            {report.status}
                          </Badge>
                        </div>
                      </CardHeader>
                      <CardContent>
                        <div className="space-y-3">
                          <div className="flex items-center justify-between text-sm">
                            <span className="text-muted-foreground">Last updated</span>
                            <span>{report.lastUpdated}</span>
                          </div>
                          <div className="flex items-center justify-between text-sm">
                            <span className="text-muted-foreground">Views</span>
                            <span className="font-medium">{report.views}</span>
                          </div>
                          <div className="flex items-center justify-between text-sm">
                            <span className="text-muted-foreground">Shared</span>
                            <Badge variant={report.shared ? "default" : "outline"} className="text-xs">
                              {report.shared ? "Public" : "Private"}
                            </Badge>
                          </div>
                          
                          <div className="flex gap-2 pt-2">
                            <Button variant="ghost" size="sm" className="flex-1 glass-button" aria-label={`View report ${report.name}`}>
                              <Eye size={14} className="mr-1" />
                              View
                            </Button>
                            <Button variant="ghost" size="sm" className="glass-button" aria-label={`Edit report ${report.name}`}>
                              <Edit size={14} />
                            </Button>
                            <Button variant="ghost" size="sm" className="glass-button" aria-label={`Share report ${report.name}`}>
                              <Share size={14} />
                            </Button>
                            <Button variant="ghost" size="sm" className="glass-button text-red-400" aria-label={`Delete report ${report.name}`}>
                              <Trash2 size={14} />
                            </Button>
                            <Button
                              variant="outline"
                              size="sm"
                              className="glass-button"
                              aria-label={`Attach evidence to ${report.name}`}
                              onClick={async () => {
                                setFetchingReportId(report.id);
                                try {
                                  const key = `report:evidence:${report.id}`;
                                  const preselected = getIds(key);
                                  const scanId = String(latestSummary.data?.scan_id || latestSummary.data?.scanId || "");
                                  let evidenceItems: Array<{ id: string; title: string; source: string; url?: string; timestamp: string; ttlMinutes?: number }> = [];
                                  if (projectIdNum && scanId && scanId !== "not_found") {
                                    try {
                                      const resp = await api.artifacts.getScanManifest(projectIdNum, scanId, { ttl_seconds: 600 });
                                      const manifest = resp.data as import("@/lib/api").EvidenceManifest;
                                      evidenceItems = (manifest?.evidence || []).map((e) => {
                                        const expiresAt = e.expires_at ? new Date(e.expires_at).getTime() : undefined;
                                        const ttlMinutes = expiresAt ? Math.max(1, Math.round((expiresAt - Date.now()) / 60000)) : undefined;
                                        return {
                                          id: String(e.id),
                                          title: e.title || "Evidence",
                                          source: e.source || (e.provider ? String(e.provider) : "Artifact"),
                                          url: e.signed_url || e.url,
                                          timestamp: new Date().toISOString(),
                                          ttlMinutes,
                                        };
                                      });
                                    } catch {
                                      // fallback below
                                    }
                                  }
                                  if (evidenceItems.length === 0) {
                                    evidenceItems = [
                                      { id: "monthly-scan", title: "Monthly SEO scan summary", source: "Audit", timestamp: new Date().toISOString(), ttlMinutes: 120 },
                                      { id: "gsc-7d", title: "GSC 7d performance", source: "GSC", timestamp: new Date().toISOString(), ttlMinutes: 180 },
                                      { id: "top-pages", title: "Top pages report", source: "Analytics", timestamp: new Date().toISOString(), ttlMinutes: 240 },
                                    ];
                                  }
                                  open(
                                    evidenceItems,
                                    {
                                      title: `Attach Evidence • ${report.name}`,
                                      description: "Select items to include for this report.",
                                      preselectIds: preselected,
                                      onAttach: (selected) => {
                                        const ids = selected.map(s => s.id);
                                        setIds(key, ids);
                                        setPerReportCounts(prev => ({ ...prev, [report.id]: selected.length }));
                                        toast({
                                          title: "Evidence attached",
                                          description: `Added ${selected.length} item(s) to ${report.name}.`,
                                        });
                                      }
                                    }
                                  );
                                } finally {
                                  setFetchingReportId(null);
                                }
                              }}
                              disabled={fetchingReportId === report.id}
                            >
                              {fetchingReportId === report.id ? (
                                <>
                                  <Loader2 size={12} className="mr-1 animate-spin" /> Loading
                                </>
                              ) : (
                                <>
                                  <Paperclip size={12} className="mr-1" /> Evidence
                                  {perReportCounts[report.id] > 0 && (
                                    <Badge variant="secondary" className="ml-2">{perReportCounts[report.id]}</Badge>
                                  )}
                                </>
                              )}
                            </Button>
                            <Button
                              variant="ghost"
                              size="sm"
                              className="glass-button"
                              onClick={() => {
                                const key = `report:evidence:${report.id}`;
                                clearIds(key);
                                setPerReportCounts(prev => ({ ...prev, [report.id]: 0 }));
                                toast({ title: "Evidence cleared", description: `Removed all items from ${report.name}.` });
                              }}
                            >
                              Clear
                            </Button>
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              )}
            </TabsContent>

            {/* Other tab contents would filter the reports array */}
            <TabsContent value="published">
              <div className="text-center py-12 text-muted-foreground">
                Published reports will appear here
              </div>
            </TabsContent>

            <TabsContent value="drafts">
              <div className="text-center py-12 text-muted-foreground">
                Draft reports will appear here  
              </div>
            </TabsContent>

            <TabsContent value="scheduled">
              <div className="text-center py-12 text-muted-foreground">
                Scheduled reports will appear here
              </div>
            </TabsContent>
          </Tabs>
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Quick Stats (live) */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg flex items-center justify-between">
                <span>Report Statistics</span>
                <Button variant="ghost" size="icon" className="glass-button" onClick={() => reporting.refetch()} disabled={reporting.isFetching} aria-label="Refresh report statistics">
                  <RefreshCcw size={16} className={reporting.isFetching ? 'animate-spin' : ''} aria-hidden="true" />
                </Button>
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="text-center">
                <div className="text-2xl font-bold text-primary">{reporting.data?.total_reports ?? '—'}</div>
                <div className="text-sm text-muted-foreground">Total Reports</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-green-400">{reporting.data?.reports_this_month ?? '—'}</div>
                <div className="text-sm text-muted-foreground">Reports This Month</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-orange-400">{reporting.data?.scheduled_reports ?? '—'}</div>
                <div className="text-sm text-muted-foreground">Scheduled Reports</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-cyan-400">{Object.keys(reporting.data?.template_usage || {}).length || '—'}</div>
                <div className="text-sm text-muted-foreground">Templates Used</div>
              </div>
            </CardContent>
          </Card>

          {/* Report Builder Widgets */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Available Widgets</CardTitle>
              <CardDescription>Drag to add to reports</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                {widgets.slice(0, 4).map((widget, index) => (
                  <div key={index} className="flex items-center gap-2 p-2 rounded-lg bg-background/30 cursor-grab hover:bg-background/50 transition-colors">
                    <widget.icon size={16} className="text-primary" />
                    <div>
                      <div className="text-sm font-medium">{widget.name}</div>
                      <div className="text-xs text-muted-foreground">{widget.category}</div>
                    </div>
                  </div>
                ))}
              </div>
              <Button variant="outline" size="sm" className="w-full mt-3 glass-button" aria-label="View all available widgets">
                View All Widgets
              </Button>
            </CardContent>
          </Card>

          {/* Recent Activity */}
          <Card>
            <CardHeader>
              <CardTitle className="text-lg">Recent Activity</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {recentActivity.map((activity, index) => (
                  <div key={index} className="text-sm">
                    <div className="font-medium">{activity.action}</div>
                    <div className="text-muted-foreground">{activity.report}</div>
                    <div className="text-xs text-muted-foreground">{activity.time}</div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Export Links Dialog */}
      <Dialog open={exportOpen} onOpenChange={setExportOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Export Evidence</DialogTitle>
            <DialogDescription>
              Download your selected evidence via signed URLs. Links expire after a short time.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {exportLinks.map((l) => (
              <div key={l.id} className="flex items-center justify-between gap-2 p-2 rounded bg-background/50">
                <div className="truncate text-sm">
                  <div className="font-medium truncate">{l.title || l.id}</div>
                  <div className="text-xs text-muted-foreground truncate">{l.url}</div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <Button asChild variant="secondary" size="sm" className="glass-button">
                    <a href={l.url} target="_blank" rel="noopener noreferrer">
                      <Download size={14} className="mr-1" /> Download
                    </a>
                  </Button>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="glass-button"
                    onClick={async () => {
                      await navigator.clipboard.writeText(l.url);
                      toast({ title: "Link copied" });
                    }}
                    aria-label="Copy link"
                  >
                    <Copy size={14} />
                  </Button>
                </div>
              </div>
            ))}
          </div>
          <DialogFooter>
            <Button
              variant="outline"
              className="glass-button"
              onClick={async () => {
                const text = exportLinks.map((l) => `${l.title || l.id}: ${l.url}`).join("\n");
                await navigator.clipboard.writeText(text);
                toast({ title: "All links copied" });
              }}
            >
              <Copy size={14} className="mr-2" /> Copy All
            </Button>
            <Button onClick={() => setExportOpen(false)}>Done</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default MyReports;