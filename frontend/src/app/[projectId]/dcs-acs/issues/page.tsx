"use client";

import React, { useState } from "react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Checkbox } from "@/components/ui/checkbox";
import { Switch } from "@/components/ui/switch";
import { useToast } from "@/components/ui/use-toast";
import { Skeleton } from "@/components/ui/skeleton";
import { 
  AlertTriangle, 
  AlertCircle, 
  Info, 
  Search, 
  Filter, 
  Download,
  Eye,
  CheckSquare,
  Loader2
} from "lucide-react";
import { Paperclip } from "lucide-react";
import { useEvidenceDrawer } from "@/components/evidence/useEvidenceDrawer";
import type { EvidenceItem } from "@/components/evidence/evidence-context";
import type { AxiosResponse } from "axios";
import { useProjectIdParam } from "@/hooks/useRouteParams";
import { useLatestDCSIssues, useIssueEvidence, useBulkActionPreview, useExecuteBulkAction, useVirtualizedIssues, useIssueChips, useScanIssues } from "@/hooks/useApi";
import { useScanContext } from "@/app/[projectId]/dcs-acs/ScanContext";
import PageTitle from "@/components/common/PageTitle";
import { DataReuseChips } from "@/components/common/DataReuseChips";
import type { DcsIssue, DcsIssueEvidenceItem } from "@/lib/api";
import { useDashboardEvents } from "@/lib/sse";
import { useQueryClient } from "@tanstack/react-query";

// Lightweight button to fetch and show server-side chips for an issue
function IssueChipsButton({ scanId, projectId, issueId }: { scanId: string; projectId?: number | null; issueId: string }) {
  const { toast } = useToast();
  const enabled = Boolean(scanId && projectId && issueId);
  const query = useIssueChips(scanId, Number(projectId), issueId);
  return (
    <Button
      variant="outline"
      size="sm"
      disabled={!enabled || query.isFetching}
      onClick={async () => {
        try {
          const res = await query.refetch();
          const count = Array.isArray((res.data as unknown as { chips?: unknown[] })?.chips)
            ? ((res.data as unknown as { chips?: unknown[] }).chips!.length)
            : 0;
          toast({ title: 'Issue Chips', description: `Loaded ${count} chip(s) for issue ${issueId}` });
        } catch (e: unknown) {
          const msg = e instanceof Error ? e.message : 'Failed to load chips';
          toast({ title: 'Error', description: msg });
        }
      }}
      aria-label={`Load chips for issue ${issueId}`}
    >
      Chips
    </Button>
  );
}

const Issues = () => {
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [selectedSeverity, setSelectedSeverity] = useState("all");
  const [selectedFreshness, setSelectedFreshness] = useState("all");
  const [searchQuery, setSearchQuery] = useState("");
  const [page, setPage] = useState(1);
  const pageSize = 20;
  const [useVirtual, setUseVirtual] = useState(false);
  const [selectedIssues, setSelectedIssues] = useState<string[]>([]);
  const [selectedEvidenceTypes, setSelectedEvidenceTypes] = useState<string[]>(['screenshots', 'performance']);
  const [showBulkPreviewModal, setShowBulkPreviewModal] = useState(false);
  const [bulkPreviewData, setBulkPreviewData] = useState<{ estimatedCredits: number; affectedPages: number } | null>(null);
  const { open } = useEvidenceDrawer();
  const { toast } = useToast();
  const projectId = useProjectIdParam();
  const queryClient = useQueryClient();
  // SSE: refresh issues data when a scan completes
  useDashboardEvents(String(projectId ?? ''), {
    withCredentials: true,
    onMessage: (evt) => {
      const type = String(evt.event || '').toUpperCase();
      const payload = evt.data as unknown;
      if (type === 'SCAN_COMPLETED' || type === 'scan_completed' || type === 'STAGE_CHANGED' || type === 'stage_changed') {
        const stage = (payload && typeof payload === 'object' && 'stage' in (payload as Record<string, unknown>))
          ? String((payload as { stage?: string }).stage)
          : undefined;
        if (type.toLowerCase().includes('stage') && stage !== 'completed') return;
        queryClient.invalidateQueries({ queryKey: ['dcs','issues','latest', projectId ?? 0] });
        queryClient.invalidateQueries({ queryKey: ['dcs','issues','virtualized'] });
      }
    },
  });
  const [attaching, setAttaching] = useState(false);
  
  // Fetch issues: respect global Scan Context when present, otherwise use latest
  const { activeScanId } = useScanContext();
  const baseParams = {
    page,
    page_size: pageSize,
    pillar: selectedCategory !== 'all' ? selectedCategory : undefined,
    severity: selectedSeverity !== 'all' ? selectedSeverity.toLowerCase() : undefined,
    freshness: selectedFreshness !== 'all' ? selectedFreshness.toLowerCase() : undefined,
    search: searchQuery || undefined,
  } as Record<string, unknown>;
  const latestIssuesQuery = useLatestDCSIssues(projectId ?? 0, baseParams);
  const byScanIssuesQuery = useScanIssues(String(activeScanId || ''), projectId ?? 0, baseParams);
  const isUsingByScan = Boolean(activeScanId);
  const issuesData = (isUsingByScan ? byScanIssuesQuery.data : latestIssuesQuery.data) as unknown as { scan_id?: string; issues?: unknown[]; total_count?: number } | undefined;
  const isLoading = isUsingByScan ? byScanIssuesQuery.isLoading : latestIssuesQuery.isLoading;
  const error = (isUsingByScan ? byScanIssuesQuery.error : latestIssuesQuery.error) as unknown as Error | null;
  const issueEvidence = useIssueEvidence();
  const bulkPreview = useBulkActionPreview();
  const bulkExecute = useExecuteBulkAction();
  const scanId = (issuesData as { scan_id?: string } | undefined)?.scan_id || String(activeScanId || '');
  const virtualized = useVirtualizedIssues(scanId, projectId ?? 0, {
    page,
    page_size: pageSize,
    pillar: selectedCategory !== 'all' ? selectedCategory : undefined,
    severity: selectedSeverity !== 'all' ? selectedSeverity.toLowerCase() : undefined,
  });

  type UIIssue = {
    id: string;
    title: string;
    severity: string;
    category: string;
    affectedPages: number;
    description: string;
    impact?: string;
    solution?: string;
    freshness?: string;
    creditsToFix?: number;
  };
  
  // Show loading state with skeleton
  if (isLoading) {
    return (
      <div className="p-6 md:p-8 space-y-6 animate-fade-in">
        <div className="space-y-4">
          <Skeleton className="h-12 w-64" />
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {[...Array(4)].map((_, i) => (
              <Skeleton key={i} className="h-24 w-full" />
            ))}
          </div>
          <Card>
            <CardContent className="p-6 space-y-4">
              {[...Array(5)].map((_, i) => (
                <Skeleton key={i} className="h-32 w-full" />
              ))}
            </CardContent>
          </Card>
        </div>
      </div>
    );
  }
  
  // Show error state
  if (error) {
    return (
      <div className="p-6 md:p-8 space-y-6 animate-fade-in">
        <div className="flex items-center justify-center min-h-[400px]">
          <div className="text-center space-y-2">
            <p className="text-muted-foreground">Failed to load DCS issues</p>
            <Button variant="outline" onClick={() => window.location.reload()}>
              Retry
            </Button>
          </div>
        </div>
      </div>
    );
  }
  
  const toTitleCase = (s: string) => s ? s.charAt(0).toUpperCase() + s.slice(1).toLowerCase() : s;

  // Map API issues (varied shapes) to UI-friendly structure
  const mapIssue = (raw: DcsIssue): UIIssue => ({
    id: String(raw.id),
    title: String(raw.title ?? raw.name ?? 'Issue'),
    severity: toTitleCase(String(raw.severity ?? 'medium')),
    category: String(raw.category ?? raw.pillar ?? 'Technical'),
    affectedPages: typeof raw.affected_pages_count === 'number' ? raw.affected_pages_count : 0,
    description: typeof raw.description === 'string'
      ? String(raw.description)
      : (typeof raw.details?.description === 'string' ? String(raw.details?.description) : ''),
    impact: undefined,
    solution: undefined,
    freshness: raw.freshness_state ? toTitleCase(String(raw.freshness_state)) : 'Fresh',
    creditsToFix: typeof raw.estimated_credits === 'number' ? raw.estimated_credits : undefined,
  });

  const mappedApiIssues: UIIssue[] = Array.isArray(issuesData?.issues)
    ? (issuesData!.issues as DcsIssue[]).map(mapIssue)
    : [];
  const vIssuesRaw = (virtualized.data as { issues?: DcsIssue[] } | undefined)?.issues || [];
  const mappedVirtualIssues: UIIssue[] = Array.isArray(vIssuesRaw) ? vIssuesRaw.map(mapIssue) : [];

  // Use real data or fallback to mock data for demo
  const issues: UIIssue[] = mappedApiIssues.length > 0 ? mappedApiIssues : [
    {
      id: "1",
      title: "Pages returning 404 errors",
      severity: "Critical",
      category: "Technical",
      affectedPages: 45,
      description: "Multiple pages are returning 404 status codes, affecting user experience and SEO.",
      impact: "High impact on crawlability and user experience",
      solution: "Review and fix broken URLs or implement proper redirects",
    },
    {
      id: "2", 
      title: "Missing title tags",
      severity: "High",
      category: "Content",
      affectedPages: 12,
      description: "Several important pages are missing title tags.",
      impact: "Reduces search engine visibility and click-through rates",
      solution: "Add unique, descriptive title tags to all pages",
    },
    {
      id: "3",
      title: "Large Cumulative Layout Shift",
      severity: "Medium",
      category: "Experience",
      affectedPages: 23,
      description: "Pages experiencing significant layout shifts during loading.",
      impact: "Poor Core Web Vitals affecting user experience and rankings",
      solution: "Optimize image loading and reserve space for dynamic content",
    },
    {
      id: "4",
      title: "Missing structured data",
      severity: "Medium", 
      category: "Schema",
      affectedPages: 67,
      description: "Key pages lack proper schema markup for better search visibility.",
      impact: "Missing rich snippets and reduced AI citation potential",
      solution: "Implement relevant schema types for each page type",
    },
    {
      id: "5",
      title: "Weak backlink profile",
      severity: "Low",
      category: "Authority",
      affectedPages: 1,
      description: "Domain has limited high-quality backlinks from authoritative sources.",
      impact: "Lower domain authority affecting overall rankings",
      solution: "Implement strategic link building campaign",
    },
  ];

  // Choose data source: server-paginated latest issues or server-virtualized
  const serverIssues = useVirtual ? mappedVirtualIssues : mappedApiIssues;
  // Prefer server data; fallback to mock and apply client filters only for fallback
  const filteredIssues = (serverIssues.length > 0 ? serverIssues : issues).filter((issue: UIIssue) => {
    if (serverIssues.length > 0) return true; // server already filtered/paged
    const matchesCategory = selectedCategory === "all" || issue.category === selectedCategory;
    const matchesSeverity = selectedSeverity === "all" || issue.severity === selectedSeverity;
    const matchesSearch = searchQuery === "" || 
      issue.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
      issue.description.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCategory && matchesSeverity && matchesSearch;
  });

  const totalCount = useVirtual
    ? (virtualized.data as { pagination?: { total_count?: number } } | undefined)?.pagination?.total_count
    : (issuesData as { total_count?: number } | undefined)?.total_count;

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case "Critical": return "destructive";
      case "High": return "default";
      case "Medium": return "secondary";
      case "Low": return "outline";
      default: return "secondary";
    }
  };

  const getSeverityIcon = (severity: string) => {
    switch (severity) {
      case "Critical": return <AlertTriangle className="h-4 w-4" />;
      case "High": return <AlertCircle className="h-4 w-4" />;
      default: return <Info className="h-4 w-4" />;
    }
  };

  const handleSelectAll = () => {
    if (selectedIssues.length === filteredIssues.length) {
      setSelectedIssues([]);
    } else {
      setSelectedIssues(filteredIssues.map((issue: UIIssue) => issue.id));
    }
  };

  const handleSelectIssue = (issueId: string) => {
    setSelectedIssues(prev => 
      prev.includes(issueId) 
        ? prev.filter(id => id !== issueId)
        : [...prev, issueId]
    );
  };

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div className="flex justify-between items-start">
        <div>
          <PageTitle subtitle="Comprehensive list of technical SEO issues found during site audit.">
            DCS Issues
          </PageTitle>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            disabled={!projectId || !scanId || filteredIssues.filter((i: UIIssue) => i.severity === "Critical").length === 0}
            onClick={async () => {
              const criticalIssues = filteredIssues.filter((i: UIIssue) => i.severity === "Critical");
              setSelectedIssues(criticalIssues.map((i: UIIssue) => i.id));
              try {
                const result = await bulkPreview.mutateAsync({ 
                  projectId: projectId!, 
                  scanId, 
                  actionId: 'auto_fix', 
                  issueIds: criticalIssues.map((i: UIIssue) => i.id) 
                });
                const data = result.data as { estimated_credits?: number; affected_pages?: number };
                setBulkPreviewData({
                  estimatedCredits: data.estimated_credits ?? criticalIssues.length * 15,
                  affectedPages: data.affected_pages ?? criticalIssues.reduce((sum: number, i: UIIssue) => sum + i.affectedPages, 0),
                });
                setShowBulkPreviewModal(true);
              } catch (e: unknown) {
                const msg = e instanceof Error ? e.message : 'Failed to preview critical fixes';
                toast({ title: 'Error', description: msg });
              }
            }}
            aria-label="Fix all critical issues"
          >
            <AlertTriangle className="h-4 w-4 mr-2" />
            Fix All Critical ({filteredIssues.filter((i: UIIssue) => i.severity === "Critical").length})
          </Button>
        </div>
      </div>

      {/* Data Reuse Status */}
      {scanId && (
        <div className="flex flex-wrap items-center gap-3 p-4 rounded-lg bg-muted/30 border border-border/40">
          <span className="text-sm font-medium text-muted-foreground">Data Sources:</span>
          <DataReuseChips
            items={[
              {
                id: "scan-data",
                label: "Scan Data",
                status: "fresh",
                ttlMinutes: 120,
                creditDelta: -50,
                description: "Latest scan results cached",
                onRefresh: () => {
                  toast({ title: "Refresh Scan", description: "Starting new scan to refresh data..." });
                },
              },
              {
                id: "issues",
                label: "Issues",
                status: "fresh",
                ttlMinutes: 90,
                description: "Issue list from latest scan",
              },
            ]}
          />
        </div>
      )}

      {/* Filters and Search */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Filter className="h-5 w-5" />
            Filters & Search
          </CardTitle>
          <CardDescription>Use search and filters to narrow down issues by category and severity.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div>
              <label htmlFor="issues-search" className="text-sm font-medium mb-1 block">Search</label>
              <div className="relative">
                <Search aria-hidden className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground h-4 w-4" />
                <Input
                  id="issues-search"
                  placeholder="Search issues..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-10"
                  aria-label="Search issues"
                />
              </div>
            </div>
            
            <div>
              <label className="text-sm font-medium mb-1 block">Category</label>
              <Select value={selectedCategory} onValueChange={setSelectedCategory}>
                <SelectTrigger aria-label="Filter by category">
                  <SelectValue placeholder="Category" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Categories</SelectItem>
                  <SelectItem value="Technical">Technical</SelectItem>
                  <SelectItem value="Content">Content</SelectItem>
                  <SelectItem value="Authority">Authority</SelectItem>
                  <SelectItem value="Experience">Experience</SelectItem>
                  <SelectItem value="Schema">Schema</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div>
              <label className="text-sm font-medium mb-1 block">Severity</label>
              <Select value={selectedSeverity} onValueChange={setSelectedSeverity}>
                <SelectTrigger aria-label="Filter by severity">
                  <SelectValue placeholder="Severity" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Severities</SelectItem>
                  <SelectItem value="Critical">Critical</SelectItem>
                  <SelectItem value="High">High</SelectItem>
                  <SelectItem value="Medium">Medium</SelectItem>
                  <SelectItem value="Low">Low</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div>
              <label className="text-sm font-medium mb-1 block">Freshness</label>
              <Select value={selectedFreshness} onValueChange={setSelectedFreshness}>
                <SelectTrigger aria-label="Filter by freshness">
                  <SelectValue placeholder="Freshness" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All States</SelectItem>
                  <SelectItem value="Fresh">Fresh</SelectItem>
                  <SelectItem value="Stale">Stale</SelectItem>
                  <SelectItem value="Degraded">Degraded</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="flex gap-2">
              <div className="flex items-center gap-2 mr-2">
                <Switch id="use-virtual" checked={useVirtual} onCheckedChange={(v) => setUseVirtual(Boolean(v))} />
                <label htmlFor="use-virtual" className="text-sm">Use Server Virtualization</label>
              </div>
              <Button variant="outline" size="sm" onClick={handleSelectAll} aria-label={selectedIssues.length === filteredIssues.length ? "Deselect all issues" : "Select all issues"}>
                <CheckSquare className="h-4 w-4 mr-2" />
                {selectedIssues.length === filteredIssues.length ? "Deselect All" : "Select All"}
              </Button>
              {selectedIssues.length > 0 && (
                <Button variant="outline" size="sm" aria-label={`Export ${selectedIssues.length} selected issues`}>
                  <Download className="h-4 w-4 mr-2" />
                  Export ({selectedIssues.length})
                </Button>
              )}
              {/* Bulk Actions (Preview & Execute) */}
              <Button
                variant="outline"
                size="sm"
                disabled={!projectId || !scanId || selectedIssues.length === 0 || bulkPreview.isPending}
                onClick={async () => {
                  try {
                    const result = await bulkPreview.mutateAsync({ projectId: projectId!, scanId, actionId: 'auto_fix', issueIds: selectedIssues });
                    const data = result.data as { estimated_credits?: number; affected_pages?: number };
                    setBulkPreviewData({
                      estimatedCredits: data.estimated_credits ?? selectedIssues.length * 10,
                      affectedPages: data.affected_pages ?? selectedIssues.length,
                    });
                    setShowBulkPreviewModal(true);
                  } catch (e: unknown) {
                    const msg = e instanceof Error ? e.message : 'Failed to preview bulk action';
                    toast({ title: 'Error', description: msg });
                  }
                }}
                aria-label="Preview bulk action for selected issues"
              >
                {bulkPreview.isPending ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : null}
                Preview Bulk
              </Button>
              <Button
                size="sm"
                className="bg-primary/90"
                disabled={!projectId || !scanId || selectedIssues.length === 0}
                onClick={async () => {
                  try {
                    await bulkExecute.mutateAsync({ projectId: projectId!, scanId, actionId: 'auto_fix', issueIds: selectedIssues });
                    toast({ title: 'Bulk Execute', description: `Triggered bulk action for ${selectedIssues.length} issue(s).` });
                  } catch (e: unknown) {
                    const msg = e instanceof Error ? e.message : 'Failed to execute bulk action';
                    toast({ title: 'Error', description: msg });
                  }
                }}
                aria-label="Execute bulk action for selected issues"
              >
                Execute Bulk
              </Button>

              {/* Virtualized Issues fetch */}
              <Button
                variant="ghost"
                size="sm"
                disabled={!projectId || !scanId || virtualized.isFetching}
                onClick={async () => {
                  try {
                    const res = await virtualized.refetch();
                    const data = res.data as unknown as { pagination?: { total_count?: number }; issues?: unknown[] };
                    const count = data?.pagination?.total_count ?? (Array.isArray(data?.issues) ? data.issues.length : 0);
                    toast({ title: 'Virtualized', description: `Loaded server-virtualized page. Count ~ ${count}` });
                  } catch (e: unknown) {
                    const msg = e instanceof Error ? e.message : 'Failed to load virtualized issues';
                    toast({ title: 'Error', description: msg });
                  }
                }}
                aria-label="Show server-virtualized issues info"
              >
                Virtualized
              </Button>
              <div className="flex items-center gap-2">
                <div>
                  <label className="text-sm font-medium mb-1 block">Evidence Types</label>
                  <Select value={selectedEvidenceTypes.join(',')} onValueChange={(value) => setSelectedEvidenceTypes(value ? value.split(',') : [])}>
                    <SelectTrigger className="w-48" aria-label="Select evidence types">
                      <SelectValue placeholder="Evidence Types" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="screenshots,performance">Screenshots + Performance</SelectItem>
                      <SelectItem value="screenshots">Screenshots Only</SelectItem>
                      <SelectItem value="performance">Performance Only</SelectItem>
                      <SelectItem value="accessibility,seo">Accessibility + SEO</SelectItem>
                      <SelectItem value="screenshots,performance,accessibility,seo">All Types</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <Button
                  variant="ghost"
                  size="sm"
                  className="glass-button"
                  disabled={attaching || !projectId}
                  aria-label="Attach evidence for selected issues"
                  onClick={async () => {
                    try {
                      setAttaching(true);
                      const targetIssues = selectedIssues.length > 0
                        ? filteredIssues.filter((i: UIIssue) => selectedIssues.includes(i.id))
                        : filteredIssues.slice(0, 5);

                      const results = await Promise.all(
                        targetIssues.map((issue) => issueEvidence.mutateAsync({ 
                          projectId: projectId!, 
                          issueId: issue.id, 
                          types: selectedEvidenceTypes.length > 0 ? selectedEvidenceTypes : undefined 
                        }))
                      );

                      const items: EvidenceItem[] = results.flatMap((res: AxiosResponse<{ items?: DcsIssueEvidenceItem[] }>) => {
                        const arr = res?.data?.items ?? [];
                        return arr.map((e) => ({
                          id: String(e.id),
                          title: String(e.title ?? 'Evidence'),
                          source: String(e.source ?? 'scan'),
                          url: e.url,
                          timestamp: String(e.timestamp ?? new Date().toISOString()),
                          ttlMinutes: typeof e.ttl_minutes === 'number' ? e.ttl_minutes : undefined,
                        } satisfies EvidenceItem));
                      });

                      open(items, {
                        title: "Attach Evidence to Issues",
                        description: `Select ${selectedEvidenceTypes.join(', ')} evidence to attach to selected issues.`,
                        onAttach: (selected) => toast({
                          title: "Evidence attached",
                          description: `Attached ${selected.length} item(s) to selected issues.`,
                        })
                      });
                    } catch (err: unknown) {
                      const message = err instanceof Error ? err.message : 'Failed to load evidence';
                      toast({ title: 'Error', description: message });
                    } finally {
                      setAttaching(false);
                    }
                  }}
                >
                  <Paperclip className="h-4 w-4 mr-2" /> {attaching ? 'Loading Evidence...' : 'Attach Evidence'}
                </Button>
              </div>
            </div>
            <p className="text-xs text-muted-foreground mt-2 md:col-span-4">Tip: Select individual issues or use “Select All”, choose evidence types, then click “Attach Evidence”.</p>
          </div>
          {/* Simple Pagination Controls (server-driven) */}
          <div className="flex items-center justify-between mt-4">
            <div className="text-xs text-muted-foreground">
              Page {page} · Page size {pageSize}{typeof totalCount === 'number' && (
                <> · Total {totalCount}</>
              )}
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={page <= 1 || isLoading}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                aria-label="Previous page"
              >
                Prev
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={isLoading || (typeof totalCount === 'number' && page * pageSize >= (totalCount as number))}
                onClick={() => setPage((p) => p + 1)}
                aria-label="Next page"
              >
                Next
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Issues Summary */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        {[
          { label: "Total Issues", value: filteredIssues.length, color: "bg-primary/20" },
          { label: "Critical", value: filteredIssues.filter((i: UIIssue) => i.severity === "Critical").length, color: "bg-red-500/20" },
          { label: "High Priority", value: filteredIssues.filter((i: UIIssue) => i.severity === "High").length, color: "bg-orange-500/20" },
          { label: "Pages Affected", value: filteredIssues.reduce((sum: number, i: UIIssue) => sum + i.affectedPages, 0), color: "bg-blue-500/20" },
        ].map((stat, index) => (
          <Card key={index}>
            <CardContent className="p-4">
              <div className="text-2xl font-bold">{stat.value}</div>
              <div className="text-sm text-muted-foreground">{stat.label}</div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Issues Table */}
      <Card>
        <CardHeader>
          <CardTitle>Issues List</CardTitle>
          <CardDescription>
            Click on any issue to view detailed information and recommended solutions
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {filteredIssues.map((issue: UIIssue) => (
              <Card key={issue.id}>
                <CardContent className="p-4">
                  <div className="flex items-start gap-4">
                    <Checkbox
                      checked={selectedIssues.includes(issue.id)}
                      onCheckedChange={() => handleSelectIssue(issue.id)}
                    />
                    
                    <div className="flex-1 space-y-2">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          {getSeverityIcon(issue.severity)}
                          <h3 className="font-semibold">{issue.title}</h3>
                          <Badge variant={getSeverityColor(issue.severity)}>
                            {issue.severity}
                          </Badge>
                          <Badge variant="outline">{issue.category}</Badge>
                          {issue.freshness && (
                            <Badge variant={issue.freshness === 'Fresh' ? 'default' : issue.freshness === 'Stale' ? 'secondary' : 'destructive'}>
                              {issue.freshness}
                            </Badge>
                          )}
                        </div>
                        <div className="flex items-center gap-2">
                          <Badge variant="outline" className="text-xs">
                            {issue.affectedPages} pages
                          </Badge>
                          {issue.creditsToFix && (
                            <Badge variant="outline" className="text-xs bg-primary/10">
                              {issue.creditsToFix} credits to fix
                            </Badge>
                          )}
                          <Button variant="ghost" size="sm" aria-label={`View details for ${issue.title}`}>
                            <Eye className="h-4 w-4 mr-2" />
                            View Details
                          </Button>
                          {/* Issue Chips (server) */}
                          <IssueChipsButton scanId={scanId} projectId={projectId} issueId={issue.id} />
                        </div>
                      </div>
                      
                      <p className="text-sm text-muted-foreground">{issue.description}</p>
                      
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-3 p-3 rounded-lg bg-background/30">
                        <div>
                          <span className="text-xs font-medium text-orange-400">Impact:</span>
                          <p className="text-xs text-muted-foreground mt-1">{issue.impact}</p>
                        </div>
                        <div>
                          <span className="text-xs font-medium text-emerald-400">Recommended Solution:</span>
                          <p className="text-xs text-muted-foreground mt-1">{issue.solution}</p>
                        </div>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
          
          {filteredIssues.length === 0 && (
            <div className="text-center py-12">
              <AlertCircle className="h-16 w-16 text-muted-foreground mx-auto mb-4 opacity-50" />
              <h3 className="text-lg font-semibold mb-2">No Issues Found</h3>
              <p className="text-muted-foreground mb-6 max-w-md mx-auto">
                {searchQuery || selectedCategory !== 'all' || selectedSeverity !== 'all' || selectedFreshness !== 'all'
                  ? "No issues match your current filters. Try adjusting your search criteria."
                  : "Great news! No issues were detected in your latest scan."}
              </p>
              {(searchQuery || selectedCategory !== 'all' || selectedSeverity !== 'all' || selectedFreshness !== 'all') && (
                <Button
                  variant="outline"
                  onClick={() => {
                    setSearchQuery("");
                    setSelectedCategory("all");
                    setSelectedSeverity("all");
                    setSelectedFreshness("all");
                  }}
                  aria-label="Clear all filters"
                >
                  Clear All Filters
                </Button>
              )}
              {!scanId && (
                <Button
                  className="mt-4"
                  onClick={() => window.location.href = `/${projectId}/dcs-acs/audit-dashboard`}
                  aria-label="Start new scan"
                >
                  Start New Scan
                </Button>
              )}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Bulk Action Preview Modal */}
      {showBulkPreviewModal && bulkPreviewData && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50" onClick={() => setShowBulkPreviewModal(false)}>
          <Card className="w-full max-w-md m-4" onClick={(e) => e.stopPropagation()}>
            <CardHeader>
              <CardTitle>Bulk Action Preview</CardTitle>
              <CardDescription>
                Review the estimated impact before executing
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">Selected Issues</p>
                  <p className="text-2xl font-bold">{selectedIssues.length}</p>
                </div>
                <div className="space-y-1">
                  <p className="text-sm text-muted-foreground">Affected Pages</p>
                  <p className="text-2xl font-bold">{bulkPreviewData.affectedPages}</p>
                </div>
                <div className="space-y-1 col-span-2">
                  <p className="text-sm text-muted-foreground">Estimated Credits</p>
                  <p className="text-3xl font-bold text-primary">{bulkPreviewData.estimatedCredits}</p>
                </div>
              </div>
              <div className="flex gap-2 pt-4">
                <Button
                  variant="outline"
                  className="flex-1"
                  onClick={() => setShowBulkPreviewModal(false)}
                >
                  Cancel
                </Button>
                <Button
                  className="flex-1"
                  disabled={bulkExecute.isPending}
                  onClick={async () => {
                    try {
                      await bulkExecute.mutateAsync({ projectId: projectId!, scanId, actionId: 'auto_fix', issueIds: selectedIssues });
                      toast({ title: 'Bulk Action Started', description: `Processing ${selectedIssues.length} issue(s). You'll be notified when complete.` });
                      setShowBulkPreviewModal(false);
                      setSelectedIssues([]);
                    } catch (e: unknown) {
                      const msg = e instanceof Error ? e.message : 'Failed to execute bulk action';
                      toast({ title: 'Error', description: msg });
                    }
                  }}
                >
                  {bulkExecute.isPending ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : null}
                  Execute
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
};

export default Issues;