"use client";

import React, { useEffect, useMemo, useState } from "react";
import type { AxiosResponse } from 'axios';
import type { ScanAccepted } from '@/lib/api';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { DCSScoreGauge } from "@/components/dashboard/DCSScoreGauge";
import { useToast } from "@/components/ui/use-toast";
import { 
  Play, 
  Globe, 
  TrendingUp, 
  AlertCircle, 
  CheckCircle, 
  Zap,
  Brain,
  Star,
  Shield
} from "lucide-react";
import { Paperclip } from "lucide-react";
import { useEvidenceDrawer } from "@/components/evidence/useEvidenceDrawer";
import { useRouter } from "next/navigation";
import { useRouteParams } from "@/lib/useRouteParams";
import { useLatestScanSummary, useLatestDCSIssues, useCreateScan, useIssueEvidence, useACSOverview, useACSRecommendations, useRecentScans, useCancelScan, useBudgetReservations, useVirtualizedIssues } from "@/hooks/useApi";
import { usePrimaryDomain, useProjectDomains } from "@/hooks/useProjects";
import PageTitle from "@/components/common/PageTitle";
import DataReuseChips, { DataChip } from "@/components/common/DataReuseChips";
import { useDashboardEvents } from "@/lib/sse";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { queryKeys } from '@/lib/queryKeys';
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { AccessibilityAnnouncement } from '@/components/ui/accessibility-components';
import { Loader2 } from "lucide-react";

const AuditDashboard = () => {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = Number(projectId);
  const router = useRouter();
  const [selectedDomain, setSelectedDomain] = useState("");
  const [scanType, setScanType] = useState<'quick' | 'standard' | 'deep'>('standard');
  const { open } = useEvidenceDrawer();
  const { toast } = useToast();
  const queryClient = useQueryClient();

  // Fetch latest DCS summary
  const {
    data: summary,
    isLoading: isSummaryLoading,
    isError: isSummaryError,
    error: summaryError,
  } = useLatestScanSummary(projectIdNum || 0);
  // Fetch latest DCS issues for the project
  const {
    data: latestIssues,
    isLoading: isIssuesLoading,
    isError: isIssuesError,
    error: issuesError,
  } = useLatestDCSIssues(projectIdNum || 0);
  const issueEvidence = useIssueEvidence();
  const acsOverview = useACSOverview(projectIdNum || 0);
  const acsRecs = useACSRecommendations(projectIdNum || 0);
  const recent = useRecentScans(projectIdNum || 0);
  const cancelScan = useCancelScan();
  // Budget reservations (read-only dashboard)
  const [resvStatus, setResvStatus] = useState<string | undefined>(undefined);
  const [resvLimit, _setResvLimit] = useState<number>(10);
  const [resvOffset, setResvOffset] = useState<number>(0);
  const { data: reservations, isLoading: isReservationsLoading } = useBudgetReservations(
    { project_id: projectIdNum, status: resvStatus, limit: resvLimit, offset: resvOffset },
    { enabled: Number.isFinite(projectIdNum) && projectIdNum > 0 }
  );
  // Budget reservations sorting
  const [resvSort, setResvSort] = useState<{ key: 'envelope' | 'reserved' | 'committed' | 'refunded' | 'status' | 'expires_at'; dir: 'asc' | 'desc' }>({ key: 'expires_at', dir: 'asc' });
  const reservationsSorted = useMemo(() => {
    const list = Array.isArray(reservations) ? [...reservations] : [];
    const { key, dir } = resvSort;
    const toNum = (v: unknown) => (typeof v === 'number' ? v : Number(v) || 0);
    return list.sort((a, b) => {
      let av: number | string = 0;
      let bv: number | string = 0;
      switch (key) {
        case 'envelope':
          av = (a.envelope_id ?? '') as string;
          bv = (b.envelope_id ?? '') as string;
          break;
        case 'status':
          av = (a.status ?? '') as string;
          bv = (b.status ?? '') as string;
          break;
        case 'expires_at':
          av = a.expires_at ? new Date(a.expires_at).getTime() : 0;
          bv = b.expires_at ? new Date(b.expires_at).getTime() : 0;
          break;
        case 'reserved':
          av = toNum(a.reserved);
          bv = toNum(b.reserved);
          break;
        case 'committed':
          av = toNum(a.committed);
          bv = toNum(b.committed);
          break;
        case 'refunded':
          av = toNum(a.refunded);
          bv = toNum(b.refunded);
          break;
      }
      const cmp = (typeof av === 'string' && typeof bv === 'string') ? av.localeCompare(bv) : ((av as number) - (bv as number));
      return dir === 'asc' ? cmp : -cmp;
    });
  }, [reservations, resvSort]);
  // Quick search filter (envelope/status)
  const [resvQuery, setResvQuery] = useState<string>('');
  const reservationsFiltered = useMemo(() => {
    const q = resvQuery.trim().toLowerCase();
    if (!q) return reservationsSorted;
    const match = (s?: string | number) => String(s ?? '').toLowerCase().includes(q);
    return (reservationsSorted || []).filter((r) =>
      match(r.envelope_id) || match(r.status) || match(r.reservation_key) || match(r.reserved) || match(r.committed) || match(r.refunded)
    );
  }, [resvQuery, reservationsSorted]);
  const handleExportCsv = () => {
    const rows = reservationsFiltered || [];
    const headers = [
      'reservation_key','envelope_id','reserved','committed','refunded','status','expires_at','project_id'
    ];
    const esc = (v: unknown) => {
      const s = String(v ?? '');
      return '"' + s.replace(/"/g, '""') + '"';
    };
    const lines = [headers.join(',')].concat(
      rows.map(r => [r.reservation_key, r.envelope_id, r.reserved, r.committed, r.refunded, r.status, r.expires_at, r.project_id].map(esc).join(','))
    );
    const blob = new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `reservations_${projectIdNum}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const createScan = useCreateScan();
  const isCreateScanPending = createScan.isPending;
  // Resolve primary and domain list for selector
  const primaryDomain = usePrimaryDomain(projectIdNum || 0);
  const { data: domainListRaw } = useProjectDomains(projectIdNum || 0);
  const domainList = useMemo(() => Array.isArray(domainListRaw) ? domainListRaw : [], [domainListRaw]);
  const sortedDomains = useMemo(() => {
    const copy = Array.isArray(domainList) ? [...domainList] : [];
    // Put primary first, then others preserving original order
    return copy.sort((a, b) => {
      const aPrimary = (a.is_primary || a.type === 'primary') ? 1 : 0;
      const bPrimary = (b.is_primary || b.type === 'primary') ? 1 : 0;
      return bPrimary - aPrimary;
    });
  }, [domainList]);
  const primaryFromList = useMemo(() => domainList.find(d => d.is_primary || d.type === 'primary')?.domain, [domainList]);
  // Set default selection to primary domain once available
  useEffect(() => {
    // Prefer the project's primary_domain (set at creation) over any competitor domains in the list
    const resolved = (primaryDomain || primaryFromList || "");
    if (resolved && !selectedDomain) {
      setSelectedDomain(resolved);
    }
  }, [primaryFromList, primaryDomain, selectedDomain]);

  const summaryStatus = String(summary?.status || "").toLowerCase();
  const orchestratorRunningStates = new Set([
    "queued",
    "reserving_credits",
    "running",
    "running_subtasks",
    "aggregating",
    "ai_enrichment",
  ]);
  const isOrchestrationRunning = orchestratorRunningStates.has(summaryStatus);
  const activeScanId = summary?.scan_id ? String(summary.scan_id) : undefined;
  // Fallback virtualized issues for preview when standard issues are empty
  const virtIssues = useVirtualizedIssues(String(activeScanId || ''), projectIdNum || 0, { page_size: 5, sort_by: 'severity', sort_order: 'desc' });

  // Budget estimates (pre-scan)
  const { data: quickEstimateResp, isLoading: isQuickEstimateLoading, refetch: refetchQuickEstimate } = useQuery({
    queryKey: queryKeys.budgets.estimate(projectIdNum, 'quick'),
    queryFn: async () => (await api.budgets.estimate(projectIdNum, 'quick')).data,
    enabled: !!projectIdNum && !isOrchestrationRunning,
    staleTime: 60_000,
  });
  const { data: deepEstimateResp, isLoading: isDeepEstimateLoading, refetch: refetchDeepEstimate } = useQuery({
    queryKey: queryKeys.budgets.estimate(projectIdNum, 'comprehensive'),
    queryFn: async () => (await api.budgets.estimate(projectIdNum, 'comprehensive')).data,
    enabled: !!projectIdNum && !isOrchestrationRunning,
    staleTime: 60_000,
  });
  const quickEstimateCredits = typeof quickEstimateResp?.estimated_credits === 'number' ? quickEstimateResp.estimated_credits : undefined;
  const deepEstimateCredits = typeof deepEstimateResp?.estimated_credits === 'number' ? deepEstimateResp.estimated_credits : undefined;
  const [estimateChips, setEstimateChips] = useState<DataChip[]>([]);
  const [budgetEvents, setBudgetEvents] = useState<DataChip[]>([]);

  const { data: activeScanStatus } = useQuery({
    queryKey: ['scan-status', projectIdNum, activeScanId, 'active'],
    queryFn: async () => (await api.scans.status(projectIdNum, activeScanId as string)).data,
    enabled: !!projectIdNum && !!activeScanId && isOrchestrationRunning,
    refetchInterval: 4000,
  });

  const orchestrationChips = useMemo(() => {
    if (!isOrchestrationRunning || !activeScanStatus) {
      return [] as Array<{ id: string; label: string; value: string }>;
    }
    const stage = String(activeScanStatus.current_stage || summaryStatus || 'running').replace(/_/g, ' ');
    const progress = typeof activeScanStatus.progress_percentage === 'number'
      ? `${Math.round(activeScanStatus.progress_percentage)}%`
      : undefined;
    const credits = typeof summary?.cost_summary?.credits_spent === 'number'
      ? `${summary.cost_summary.credits_spent} credits`
      : undefined;
    return [
      { id: 'stage', label: 'Stage', value: stage },
      progress ? { id: 'progress', label: 'Progress', value: progress } : null,
      credits ? { id: 'credits', label: 'Credits', value: credits } : null,
    ].filter(Boolean) as Array<{ id: string; label: string; value: string }>;
  }, [activeScanStatus, isOrchestrationRunning, summary?.cost_summary?.credits_spent, summaryStatus]);

  const scanActionsDisabled = isCreateScanPending || isOrchestrationRunning;

  const handleRunScan = async () => {
    const targetDomain = selectedDomain;
    if (!projectId || !targetDomain) {
      toast({ title: "Select a domain", description: "Please choose a domain to scan.", variant: "destructive" });
      return;
    }
    if (scanActionsDisabled) {
      toast({ title: "Scan already in progress", description: "Please wait for the current orchestration to finish before starting another scan.", variant: "default" });
      return;
    }
    try {
      const resp = await createScan.mutateAsync({ projectId: projectIdNum, scanType: scanType, target: `https://${targetDomain}` }) as AxiosResponse<ScanAccepted>;
      const scan_id = resp?.data?.scan_id ?? undefined;
      if (scan_id) {
        toast({ title: "Scan started", description: `Scan ID: ${scan_id}` });
        // Stay on Command Center; reflect selection in URL for shared Scan Context
        router.replace(`/${projectIdNum}/dcs-acs/audit-dashboard?scanId=${scan_id}`);
      } else {
        toast({ title: "Scan started", description: "Tracking progress in Command Center..." });
      }
    } catch (e: unknown) {
      const message = e instanceof Error ? e.message : String(e);
      toast({ title: "Failed to start scan", description: message, variant: "destructive" });
    }
  };

  const dcsCategories = useMemo(() => {
    const pillars = summary?.dcs_scores?.pillars || [];
    if (pillars.length === 0) {
      return [
        { name: "Technical", score: 0, max: 100, color: "bg-emerald-500" },
        { name: "Content", score: 0, max: 100, color: "bg-blue-500" },
        { name: "Authority", score: 0, max: 100, color: "bg-purple-500" },
        { name: "Experience", score: 0, max: 100, color: "bg-orange-500" },
        { name: "Schema", score: 0, max: 100, color: "bg-cyan-500" },
      ];
    }
    const colorCycle = ["bg-emerald-500", "bg-blue-500", "bg-purple-500", "bg-orange-500", "bg-cyan-500"];
    return pillars.map((p, idx) => ({ name: p.name, score: Number(p.score || 0), max: 100, color: colorCycle[idx % colorCycle.length] }));
  }, [summary]);

  // ACS metrics are rendered directly from acsOverview; no static constants needed here.

  // Inline component to show scan status/progress for running/queued scans
  function RecentScanRow({ scanId, status }: { scanId: string; status: string }) {
    const enabled = (status === 'running' || status === 'running_subtasks' || status === 'aggregating' || status === 'queued' || status === 'reserving_credits');
    const { data } = useQuery({
      queryKey: ['scan-status', projectIdNum, scanId],
      queryFn: async () => (await api.scans.status(projectIdNum, scanId)).data,
      enabled,
      refetchInterval: enabled ? 4000 : false,
    });
    const stage: string = data?.current_stage || (enabled ? 'In Progress' : status);
    const pct: number = typeof data?.progress_percentage === 'number' ? data.progress_percentage : (status === 'completed' ? 100 : 0);
    return (
      <div className="flex items-center gap-3">
        <Badge variant={status === 'completed' ? 'secondary' : status === 'failed' ? 'destructive' : 'outline'} className="capitalize">{stage.replace(/_/g,' ')}</Badge>
        <div className="w-40">
          <Progress value={pct} className="h-2" />
        </div>
        <span className="text-xs text-muted-foreground w-10 text-right">{pct}%</span>
      </div>
    );
  }

  const creditEstimate = typeof summary?.cost_summary?.credits_spent === 'number'
    ? summary.cost_summary.credits_spent
    : undefined;

  useDashboardEvents(String(projectIdNum || ''), {
    withCredentials: true,
    onOpen: () => {
      // Resync estimates and summary on reconnect to cover missed events while offline
      queryClient.invalidateQueries({ queryKey: queryKeys.budgets.estimate(projectIdNum, 'quick') });
      queryClient.invalidateQueries({ queryKey: queryKeys.budgets.estimate(projectIdNum, 'comprehensive') });
      queryClient.invalidateQueries({ queryKey: queryKeys.dcs.summaryLatest(projectIdNum || 0) });
      queryClient.invalidateQueries({ queryKey: ['budgets', 'reservations'] });
    },
    onMessage: (evt) => {
      const type = String(evt.event || '').toUpperCase();
      const payload = evt.data;
      
      // Handle scan completion events
      if (payload && typeof payload === 'object') {
        const payloadType = (payload as { type?: string }).type;
        const stage = (payload as { stage?: string }).stage;
        
        // Invalidate queries when scan completes (handles both event types)
        if (payloadType === 'scan_completed' || (payloadType === 'stage_changed' && stage === 'completed')) {
          queryClient.invalidateQueries({ queryKey: ['dcs', 'summary', 'latest', projectIdNum] });
          queryClient.invalidateQueries({ queryKey: ['dcs', 'issues', 'latest', projectIdNum] });
          queryClient.invalidateQueries({ queryKey: ['scans', 'recent', projectIdNum] });
          queryClient.invalidateQueries({ queryKey: ['budgets', 'reservations'] });
          
          const scores = (payload as { scores?: { overall?: number } }).scores;
          const dcsScore = scores?.overall;
          
          toast({ 
            title: "Scan completed", 
            description: dcsScore 
              ? `Dashboard updated with DCS score: ${dcsScore}` 
              : "Dashboard data has been updated with the latest scan results." 
          });
        }
      }
      
      // Handle PROGRESS_UPDATE for scan completion
      if (type === 'PROGRESS_UPDATE') {
        const payload = evt.data;
        if (payload && typeof payload === 'object') {
          const status = (payload as { status?: string }).status;
          const stage = (payload as { stage?: string }).stage;
          if (status === 'completed' || stage === 'completed') {
            queryClient.invalidateQueries({ queryKey: ['dcs', 'summary', 'latest', projectIdNum] });
            queryClient.invalidateQueries({ queryKey: ['dcs', 'issues', 'latest', projectIdNum] });
            queryClient.invalidateQueries({ queryKey: ['scans', 'recent', projectIdNum] });
            queryClient.invalidateQueries({ queryKey: ['budgets', 'reservations'] });
            
            const scores = (payload as { scores?: { overall?: number } }).scores;
            const dcsScore = scores?.overall;
            
            toast({ 
              title: "Scan completed", 
              description: dcsScore 
                ? `Dashboard updated with DCS score: ${dcsScore}` 
                : "Dashboard data has been updated with the latest scan results." 
            });
          }
        }
      }
      
      if (type.includes('BUDGET') || type === 'CACHE_HIT') {
        queryClient.invalidateQueries({ queryKey: queryKeys.budgets.estimate(projectIdNum, 'quick') });
        queryClient.invalidateQueries({ queryKey: queryKeys.budgets.estimate(projectIdNum, 'comprehensive') });
        queryClient.invalidateQueries({ queryKey: queryKeys.dcs.summaryLatest(projectIdNum || 0) });
        queryClient.invalidateQueries({ queryKey: ['budgets', 'reservations'] });
        if (payload && typeof payload === 'object') {
          const credits = (payload as { credits_saved?: number; credits_spent?: number; ttl_minutes?: number; source?: string })?.credits_saved ?? (payload as { credits_spent?: number }).credits_spent;
          const ttl = (payload as { ttl_minutes?: number }).ttl_minutes;
          const chip: DataChip = {
            id: `budget-${Date.now()}`,
            label: (payload as { source?: string }).source ?? 'Budget Update',
            creditDelta: typeof credits === 'number' ? credits : undefined,
            ttlMinutes: typeof ttl === 'number' ? ttl : undefined,
            status: typeof ttl === 'number' && ttl <= 0 ? 'expired' : undefined,
            description: 'Live budget event from orchestration',
          };
          setBudgetEvents((prev) => [chip, ...prev].slice(0, 4));
        }
      }
    },
  });

  useEffect(() => {
    const chips: DataChip[] = [];
    if (typeof quickEstimateCredits === 'number') {
      chips.push({
        id: 'quick-estimate',
        label: 'Quick Audit',
        creditDelta: -quickEstimateCredits,
        ttlMinutes: 90,
        status: 'fresh',
        description: 'Estimated credits for a quick audit via budget planner',
        onRefresh: () => void refetchQuickEstimate(),
      });
    }
    if (typeof deepEstimateCredits === 'number') {
      chips.push({
        id: 'deep-estimate',
        label: 'Deep Audit',
        creditDelta: -deepEstimateCredits,
        ttlMinutes: 180,
        status: 'fresh',
        description: 'Estimated credits for a comprehensive audit',
        onRefresh: () => void refetchDeepEstimate(),
      });
    }
    if (typeof summary?.cost_summary?.credits_saved === 'number' && summary.cost_summary.credits_saved > 0) {
      chips.unshift({
        id: 'cache-savings',
        label: 'Cache Savings',
        creditDelta: summary.cost_summary.credits_saved,
        ttlMinutes: 120,
        status: 'fresh',
        description: 'Credits saved from cached analyzer results',
        onRefresh: () => {
          queryClient.invalidateQueries({ queryKey: ['dcs', 'summary', 'latest', projectIdNum || 0] });
          queryClient.invalidateQueries({ queryKey: ['scans', 'recent', projectIdNum || 0] });
        },
      });
    }
    setEstimateChips(chips);
  }, [quickEstimateCredits, deepEstimateCredits, summary?.cost_summary?.credits_saved, refetchQuickEstimate, refetchDeepEstimate, projectIdNum, queryClient]);

  const issuesErrorMessage = issuesError instanceof Error ? issuesError.message : undefined;
  const summaryErrorMessage = summaryError instanceof Error ? summaryError.message : undefined;

  return (
    <div className="p-6 md:p-8 space-y-8 animate-fade-in">
      {(isSummaryError || isIssuesError || acsOverview.isError || acsRecs.isError || recent.isError) && (
        <Alert variant="destructive" className="border-destructive/40">
          <AlertTitle>Some data could not be loaded</AlertTitle>
          <AlertDescription className="space-y-1 text-sm">
            {summaryErrorMessage && <div>DCS summary: {summaryErrorMessage}</div>}
            {issuesErrorMessage && <div>Issues: {issuesErrorMessage}</div>}
            {acsOverview.error && <div>ACS overview: {(acsOverview.error as Error).message}</div>}
            {acsRecs.error && <div>ACS recommendations: {(acsRecs.error as Error).message}</div>}
            {recent.error && <div>Recent scans: {(recent.error as Error).message}</div>}
          </AlertDescription>
        </Alert>
      )}

      <div className="flex justify-between items-start">
        <div>
          <PageTitle subtitle="Comprehensive Digital Command Score and AI Citation Score analysis for your domain.">
            DCS & ACS Command Center
          </PageTitle>
        </div>
      </div>

      {isOrchestrationRunning && orchestrationChips.length > 0 && (
        <Card className="border-primary/40 bg-primary/5">
          <CardHeader className="py-3">
            <CardTitle className="text-sm font-semibold text-primary">Active audit in progress</CardTitle>
            <CardDescription className="text-xs text-primary/80">
              We&apos;re finishing up your latest scan. You&apos;ll be able to trigger another run once it completes.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-wrap gap-2 pt-0 pb-3">
            {orchestrationChips.map((chip) => (
              <Badge key={chip.id} variant="outline" className="bg-primary/10 text-primary border-primary/40">
                {chip.label}: {chip.value}
              </Badge>
            ))}
          </CardContent>
          <AccessibilityAnnouncement priority="polite">
            Audit scan currently running. Stage: {orchestrationChips.find(c => c.label === 'Stage')?.value || 'processing'}
          </AccessibilityAnnouncement>
        </Card>
      )}

      {/* Scan Control Section */}
      <Card aria-busy={isCreateScanPending}>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Globe className="h-5 w-5" />
            Scan Control
          </CardTitle>
          <CardDescription>
            Run comprehensive DCS & ACS analysis on your domain or competitors
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex gap-4 items-end flex-col sm:flex-row">
            <div className="flex-1 space-y-2">
              <div className="flex items-center justify-between">
                <label className="text-sm font-medium" htmlFor="scan-domain">Select Domain</label>
                <div className="flex items-center gap-2 text-xs text-muted-foreground">
                  <span>Competitors</span>
                  <Badge variant="outline" className="capitalize">
                    {Math.max(0, sortedDomains.filter((d) => !(d.is_primary || d.type === 'primary')).length)} / 4
                  </Badge>
                </div>
              </div>
              <Select value={selectedDomain} onValueChange={setSelectedDomain}>
                <SelectTrigger id="scan-domain" aria-label="Select domain to scan">
                  <SelectValue placeholder="Choose domain to analyze" />
                </SelectTrigger>
                <SelectContent>
                  {sortedDomains.map((d) => (
                    <SelectItem key={String(d.id)} value={d.domain}>
                      <div className="flex items-center justify-between w-full">
                        <div className="flex flex-col">
                          <span className="truncate max-w-[220px]" title={d.domain}>{d.domain}</span>
                          {d.validation_state && (
                            <span className="text-[11px] text-muted-foreground capitalize">{String(d.validation_state)}</span>
                          )}
                        </div>
                        <Badge variant={(d.is_primary || d.type === 'primary') ? 'secondary' : 'outline'} className="ml-2">
                          {(d.is_primary || d.type === 'primary') ? 'Primary' : 'Competitor'}
                        </Badge>
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <div className="text-xs text-muted-foreground">
                {primaryDomain
                  ? "Defaulted to your project's primary domain. Select a competitor to run comparison scans."
                  : "No primary domain configured. Set one in Project Settings to unlock full orchestration."}
              </div>
              <div className="flex flex-wrap gap-2 text-xs text-primary">
                <Button variant="link" className="p-0 h-auto" onClick={() => router.push(`/${projectId}/settings/domains`)}>
                  Manage Domains
                </Button>
                <Button variant="link" className="p-0 h-auto" onClick={() => router.push(`/${projectId}/settings/integrations`)}>
                  Connect Integrations
                </Button>
                <Button variant="link" className="p-0 h-auto" onClick={() => router.push(`/${projectId}/settings/billing-credits`)}>
                  View Credits
                </Button>
              </div>
            </div>
            
            {/* Scan Type Selector */}
            <div className="space-y-2">
              <label className="text-sm font-medium">Scan Type</label>
              <Select value={scanType} onValueChange={(v) => setScanType(v as typeof scanType)}>
                <SelectTrigger aria-label="Select scan type">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="quick">
                    <div className="flex flex-col py-1">
                      <span className="font-medium">Quick Scan</span>
                      <span className="text-xs text-muted-foreground">
                        25 pages, 3 PSI samples • 2-5 minutes • ~50 credits
                      </span>
                    </div>
                  </SelectItem>
                  <SelectItem value="standard">
                    <div className="flex flex-col py-1">
                      <span className="font-medium">Standard Scan</span>
                      <span className="text-xs text-muted-foreground">
                        50 pages, 5 PSI samples • 5-10 minutes • ~100 credits
                      </span>
                    </div>
                  </SelectItem>
                  <SelectItem value="deep">
                    <div className="flex flex-col py-1">
                      <span className="font-medium">Deep Scan</span>
                      <span className="text-xs text-muted-foreground">
                        100 pages, 10 PSI samples • 10-20 minutes • ~200 credits
                      </span>
                    </div>
                  </SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <Button 
              onClick={handleRunScan}
              disabled={!selectedDomain || scanActionsDisabled}
              aria-disabled={!selectedDomain || scanActionsDisabled}
              aria-label={isCreateScanPending ? 'Starting scan' : 'Run new scan'}
            >
              {isCreateScanPending ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Play className="h-4 w-4 mr-2" />}
              {isCreateScanPending ? "Starting..." : "Run New Scan"}
            </Button>
            {isCreateScanPending && (
              <AccessibilityAnnouncement priority="polite">
                Starting new scan for domain {selectedDomain}
              </AccessibilityAnnouncement>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Quick Actions (credit estimate pending) */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Zap className="h-5 w-5 text-primary" /> Quick Actions
          </CardTitle>
          <CardDescription>
            Run a light or full audit. Estimates shown below are pre-scan and computed via the budget planner; actual credits may vary slightly at runtime.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex items-center gap-3 flex-wrap">
            <Button
              className="bg-primary/90"
              onClick={async () => {
                try {
                  const target = (primaryDomain || primaryFromList || '').trim();
                  if (!target) {
                    toast({ title: 'No primary domain', description: 'Set a primary domain in Project Settings first.', variant: 'destructive' });
                    return;
                  }
                  if (scanActionsDisabled) {
                    toast({ title: 'Scan already running', description: 'Wait for the current audit to finish before starting another.', variant: 'default' });
                    return;
                  }
                  const resp = await createScan.mutateAsync({ projectId: projectIdNum, scanType: 'quick', target: `https://${target}` }) as AxiosResponse<ScanAccepted>;
                  const sid = resp?.data?.scan_id;
                  toast({ title: 'Quick audit started', description: sid ? `Scan ID: ${sid}` : 'Redirecting…' });
                  if (sid) router.replace(`/${projectIdNum}/dcs-acs/audit-dashboard?scanId=${sid}`);
                } catch (e: unknown) {
                  toast({ title: 'Failed to start quick audit', description: e instanceof Error ? e.message : String(e), variant: 'destructive' });
                }
              }}
              disabled={scanActionsDisabled}
              aria-disabled={scanActionsDisabled}
            >Quick Audit</Button>
            <Button
              variant="outline"
              onClick={async () => {
                try {
                  const target = (primaryFromList || primaryDomain || '').trim();
                  if (!target) {
                    toast({ title: 'No primary domain', description: 'Set a primary domain in Project Settings first.', variant: 'destructive' });
                    return;
                  }
                  if (scanActionsDisabled) {
                    toast({ title: 'Scan already running', description: 'Wait for the current audit to finish before starting another.', variant: 'default' });
                    return;
                  }
                  const resp = await createScan.mutateAsync({ projectId: projectIdNum, scanType: 'deep', target: `https://${target}` }) as AxiosResponse<ScanAccepted>;
                  const sid = resp?.data?.scan_id;
                  toast({ title: 'Deep audit started', description: sid ? `Scan ID: ${sid}` : 'Redirecting…' });
                  if (sid) router.replace(`/${projectIdNum}/dcs-acs/audit-dashboard?scanId=${sid}`);
                } catch (e: unknown) {
                  toast({ title: 'Failed to start deep audit', description: e instanceof Error ? e.message : String(e), variant: 'destructive' });
                }
              }}
              disabled={scanActionsDisabled}
              aria-disabled={scanActionsDisabled}
            >Deep Audit</Button>
            <div className="ml-auto w-full lg:w-auto">
              <div className="flex flex-col gap-2 text-sm text-muted-foreground">
                {typeof creditEstimate === 'number' && (
                  <div>
                    Last complete scan consumed approximately <strong>{creditEstimate}</strong> credits.
                  </div>
                )}
                {(isQuickEstimateLoading || isDeepEstimateLoading) ? (
                  <div className="text-xs">Fetching credit estimates…</div>
                ) : (
                  (typeof quickEstimateCredits === 'number' || typeof deepEstimateCredits === 'number') && (
                    <div className="text-xs">
                      {typeof quickEstimateCredits === 'number' && (
                        <div>Quick audit estimate: <strong>{quickEstimateCredits}</strong> credits</div>
                      )}
                      {typeof deepEstimateCredits === 'number' && (
                        <div>Deep audit estimate: <strong>{deepEstimateCredits}</strong> credits</div>
                      )}
                    </div>
                  )
                )}
                <DataReuseChips
                  items={[...estimateChips, ...budgetEvents]}
                />
              </div>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Main Dashboard - Two Column Layout */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column (65% - DCS) */}
        <div className="lg:col-span-2 space-y-6">
          {/* DCS Score Display */}
          <Card aria-busy={isSummaryLoading}>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Zap className="h-5 w-5 text-primary" />
                Digital Command Score (DCS)
              </CardTitle>
              <CardDescription>
                Comprehensive technical SEO health assessment
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="flex items-center justify-center mb-6 min-h-[140px]">
                {isSummaryLoading ? (
                  <div className="flex flex-col items-center justify-center gap-2" aria-label="Loading DCS gauge">
                    <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
                    <div className="text-xs text-muted-foreground">Loading latest DCS score…</div>
                    <AccessibilityAnnouncement priority="polite">
                      Loading Digital Command Score data
                    </AccessibilityAnnouncement>
                  </div>
                ) : (
                  (() => {
                    const tRaw = String(summary?.dcs_scores?.trend || '').toLowerCase();
                    const trend: 'up' | 'down' | 'neutral' = tRaw === 'up' ? 'up' : tRaw === 'down' ? 'down' : 'neutral';
                    return (
                      <DCSScoreGauge 
                        score={Number(summary?.dcs_scores?.overall_score || 0)} 
                        trend={trend}
                        trendValue={0} 
                      />
                    );
                  })()
                )}
              </div>
              
              {/* Category Scores */}
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {isSummaryLoading
                  ? Array.from({ length: 3 }).map((_, i) => (
                      <Card key={i}>
                        <CardContent className="p-4 space-y-2">
                          <div className="h-4 w-24 bg-muted rounded animate-pulse" />
                          <div className="h-2 w-full bg-muted rounded animate-pulse" />
                        </CardContent>
                      </Card>
                    ))
                  : dcsCategories.map((category) => (
                      <Card key={category.name}>
                        <CardContent className="p-4">
                          <div className="flex items-center justify-between mb-2">
                            <span className="text-sm font-medium">{category.name}</span>
                            <Badge variant="secondary">{Math.round(category.score)}/{category.max}</Badge>
                          </div>
                          <Progress 
                            value={(category.score / category.max) * 100} 
                            className="h-2"
                          />
                        </CardContent>
                      </Card>
                    ))}
              </div>
            </CardContent>
          </Card>

          {/* Critical Issues Preview (wired to latest issues) */}
          <Card aria-busy={isIssuesLoading}>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AlertCircle className="h-5 w-5 text-orange-500" />
                Critical Issues Preview
              </CardTitle>
              <CardDescription>
                Top priority issues that need immediate attention
              </CardDescription>
              <div className="mt-2">
                <Button
                  variant="ghost"
                  size="sm"
                  className="glass-button"
                  onClick={async () => {
                    try {
                      // Pick the first top issue or bail out
                      const top = (latestIssues?.issues || [])[0];
                      if (!top) {
                        toast({ title: "No issues available", description: "Run a scan to generate issues.", variant: "destructive" });
                        return;
                      }
                      const issueId = String(top.id);
                      const resp = await issueEvidence.mutateAsync({ projectId: projectIdNum, issueId });
                      const evidenceData = await (async () => resp.data)();
                      // Backend returns both items and evidence aliases (per F-20250911-004)
                      const evidenceItems = (evidenceData?.evidence || evidenceData?.items || []) as Array<{ id: string; title?: string; source?: string; url?: string; timestamp?: string; ttl_minutes?: number }>;
                      open(
                        evidenceItems.map((e) => ({
                          id: String(e.id),
                          title: e.title || 'Evidence',
                          source: e.source || 'Audit',
                          url: e.url,
                          timestamp: e.timestamp || new Date().toISOString(),
                          ttlMinutes: typeof e.ttl_minutes === 'number' ? e.ttl_minutes : 60,
                        })),
                        {
                          title: "Attach Evidence",
                          description: "Attach relevant audit findings to share or log.",
                          onAttach: (selected) => toast({
                            title: "Evidence attached",
                            description: `Added ${selected.length} item(s) to audit.`
                          })
                        }
                      );
                    } catch {
                      toast({ title: "Failed to load evidence", description: "Please try again", variant: "destructive" });
                    }
                  }}
                >
                  <Paperclip className="h-4 w-4 mr-2" /> Attach Evidence
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {(isIssuesLoading || !latestIssues) && (
                  <div className="space-y-3" aria-label="Loading critical issues">
                    {Array.from({ length: 3 }).map((_, i) => (
                      <div key={i} className="h-10 w-full bg-muted rounded animate-pulse" />
                    ))}
                    {isIssuesLoading && (
                      <AccessibilityAnnouncement priority="polite">
                        Loading critical issues data
                      </AccessibilityAnnouncement>
                    )}
                  </div>
                )}
                {(() => {
                  const virtualIssues = (((virtIssues?.data as { issues?: Array<{
                    id: string | number;
                    name?: string;
                    title?: string;
                    pillar?: string;
                    severity?: string;
                    affected_pages_count?: number;
                    details?: Record<string, unknown>;
                  }>} | undefined)?.issues) ?? []);
                  const list = ((latestIssues?.issues && latestIssues.issues.length > 0)
                    ? latestIssues.issues.slice(0, 5)
                    : virtualIssues.slice(0, 5)) as Array<{
                      id: string | number;
                      name?: string;
                      title?: string;
                      pillar?: string;
                      severity?: string;
                      affected_pages_count?: number;
                      details?: Record<string, unknown>;
                    }>;
                  return list.map((iss) => {
                  const sev = String(iss.severity || (iss as { details?: Record<string, unknown> }).details?.['severity'] || '').toLowerCase();
                  type BadgeVariant = 'default' | 'secondary' | 'destructive' | 'outline';
                  const badgeVariant: BadgeVariant = (sev === 'critical' || sev === 'high') ? 'destructive' : (sev === 'medium' ? 'default' : 'secondary');
                  const affected = typeof iss.affected_pages_count === 'number' ? iss.affected_pages_count : undefined;
                  return (
                    <div key={String(iss.id)} className="flex items-center justify-between p-3 rounded-lg bg-background/50">
                      <div className="flex items-center gap-3">
                        <Badge variant={badgeVariant}>{affected ?? '!'}</Badge>
                        <span className="text-sm">{iss.name || iss.title || `Issue ${String(iss.id)}`}</span>
                      </div>
                      <Button variant="ghost" size="sm" onClick={() => {
                        // Open canonical Issues page for full list
                        router.push(`/${projectId}/dcs-acs/issues`);
                      }}>View</Button>
                    </div>
                  );
                  });
                })()}
                {(() => {
                  const vIssues = ((virtIssues?.data as { issues?: unknown[] } | undefined)?.issues ?? []);
                  const noLatest = !latestIssues?.issues || latestIssues.issues.length === 0;
                  const noVirtual = vIssues.length === 0;
                  return (noLatest && noVirtual) ? (
                    <div className="text-sm text-muted-foreground">No issues yet. Run a scan to populate.</div>
                  ) : null;
                })()}
              </div>
            </CardContent>
          </Card>

        </div>

        {/* Right Column (35% - ACS + Budgets) */}
        <div className="space-y-6">
          {/* ACS Overview */}
          <Card aria-busy={acsOverview.isLoading}>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Brain className="h-5 w-5 text-cyan-400" />
                AI Citation Score (ACS)
              </CardTitle>
              <CardDescription>
                AI readiness and citation optimization
              </CardDescription>
            </CardHeader>
            <CardContent>
              {acsOverview.isLoading ? (
                <div className="space-y-3" aria-label="Loading ACS overview">
                  <div className="h-6 w-40 bg-muted rounded animate-pulse" />
                  <div className="h-10 w-full bg-muted/70 rounded animate-pulse" />
                  <div className="h-8 w-full bg-muted/60 rounded animate-pulse" />
                  <AccessibilityAnnouncement priority="polite">
                    Loading AI Citation Score data
                  </AccessibilityAnnouncement>
                </div>
              ) : acsOverview.data ? (
                <>
                  <div className="text-center mb-6">
                    <div className="text-4xl font-bold text-primary mb-2">
                      {(acsOverview.data.acs_score ?? 0).toFixed(1)} / 5.0
                    </div>
                    <Badge className="bg-emerald-500/20 text-emerald-400 border-emerald-500/50" aria-label={`AI Readiness citation score ${String(acsOverview.data.readiness?.citation_score || 'unknown')}`} title={`AI Readiness: ${String(acsOverview.data.readiness?.citation_score || '—')}`}>
                      AI Readiness: {(acsOverview.data.readiness?.citation_score || '—')}
                    </Badge>
                  </div>
                  <div className="space-y-4">
                    <div className="flex items-center justify-between p-3 rounded-lg bg-background/30">
                      <div className="flex items-center gap-3">
                        <Shield className="h-4 w-4 text-cyan-400" />
                        <span className="text-sm font-medium">Schema Coverage</span>
                      </div>
                      <Badge variant="secondary" aria-label={`Schema coverage ${Math.round((acsOverview.data.readiness?.schema_coverage ?? 0) * 100)} percent`} title={`Schema coverage: ${Math.round((acsOverview.data.readiness?.schema_coverage ?? 0) * 100)}%`}>
                        {Math.round((acsOverview.data.readiness?.schema_coverage ?? 0) * 100)}%
                      </Badge>
                    </div>
                    <div className="flex items-center justify-between p-3 rounded-lg bg-background/30">
                      <div className="flex items-center gap-3">
                        <CheckCircle className="h-4 w-4 text-cyan-400" />
                        <span className="text-sm font-medium">LLM.txt</span>
                      </div>
                      <Badge variant="secondary" aria-label={`LLM.txt ${acsOverview.data.readiness?.llm_txt ? 'present' : 'missing'}`} title={`LLM.txt ${acsOverview.data.readiness?.llm_txt ? 'present' : 'missing'}`}>
                        {acsOverview.data.readiness?.llm_txt ? 'Present' : 'Missing'}
                      </Badge>
                    </div>
                    <div className="flex items-center justify-between p-3 rounded-lg bg-background/30">
                      <div className="flex items-center gap-3">
                        <Star className="h-4 w-4 text-cyan-400" />
                        <span className="text-sm font-medium">Author Markup</span>
                      </div>
                      <Badge variant="secondary" aria-label={`Author markup ${acsOverview.data.readiness?.author_markup ? 'present' : 'missing'}`} title={`Author markup ${acsOverview.data.readiness?.author_markup ? 'present' : 'missing'}`}>
                        {acsOverview.data.readiness?.author_markup ? 'Present' : 'Missing'}
                      </Badge>
                    </div>
                  </div>
                </>
              ) : (
                <div className="text-sm text-muted-foreground">Unable to load ACS readiness data.</div>
              )}
            </CardContent>
          </Card>

          {/* Budget Reservations (read-only) */}
          {Number.isFinite(projectIdNum) && projectIdNum > 0 && (
            <Card aria-busy={isReservationsLoading}>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Shield className="h-5 w-5 text-primary" /> Budget Reservations
                </CardTitle>
                <CardDescription>
                  Recent active/committed/refunded holds for this project
                </CardDescription>
              </CardHeader>
              <CardContent>
                {/* Controls: status filter + pagination */}
                <div className="flex items-center justify-between gap-2 mb-3">
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-muted-foreground">Status</span>
                    <Select
                      value={(resvStatus ?? 'all')}
                      onValueChange={(v) => setResvStatus(v === 'all' ? undefined : v)}
                    >
                      <SelectTrigger className="h-8 w-36" aria-label="Filter reservations by status">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="all">All</SelectItem>
                        <SelectItem value="active">Active</SelectItem>
                        <SelectItem value="committed">Committed</SelectItem>
                        <SelectItem value="refunded">Refunded</SelectItem>
                        <SelectItem value="expired">Expired</SelectItem>
                      </SelectContent>
                    </Select>
                    <Input
                      className="h-8 w-56"
                      placeholder="Search envelope or status..."
                      value={resvQuery}
                      onChange={(e) => setResvQuery(e.target.value)}
                      aria-label="Search reservations"
                    />
                  </div>
                  <div className="flex items-center gap-2 text-xs">
                    <span className="text-muted-foreground">Rows: {resvLimit}</span>
                    <Button variant="outline" size="sm" disabled={resvOffset === 0} onClick={() => setResvOffset(Math.max(0, resvOffset - resvLimit))}>Prev</Button>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={((reservations?.length ?? 0) < resvLimit)}
                      onClick={() => setResvOffset(resvOffset + resvLimit)}
                    >
                      Next
                    </Button>
                    <Button variant="secondary" size="sm" onClick={handleExportCsv}>Export CSV</Button>
                  </div>
                </div>
                {isReservationsLoading ? (
                  <div className="space-y-2" aria-label="Loading budget reservations">
                    {Array.from({ length: 3 }).map((_, i) => (
                      <div key={i} className="h-8 w-full bg-muted rounded animate-pulse" />
                    ))}
                  </div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="text-xs text-muted-foreground">
                          <th className="text-left py-2 pr-3">
                            <button className="hover:underline" onClick={() => setResvSort((s) => ({ key: 'envelope', dir: s.key === 'envelope' && s.dir === 'asc' ? 'desc' : 'asc' }))}>
                              Envelope {resvSort.key === 'envelope' ? (resvSort.dir === 'asc' ? '▲' : '▼') : ''}
                            </button>
                          </th>
                          <th className="text-right py-2 px-3">
                            <button className="hover:underline" onClick={() => setResvSort((s) => ({ key: 'reserved', dir: s.key === 'reserved' && s.dir === 'asc' ? 'desc' : 'asc' }))}>
                              Reserved {resvSort.key === 'reserved' ? (resvSort.dir === 'asc' ? '▲' : '▼') : ''}
                            </button>
                          </th>
                          <th className="text-right py-2 px-3">
                            <button className="hover:underline" onClick={() => setResvSort((s) => ({ key: 'committed', dir: s.key === 'committed' && s.dir === 'asc' ? 'desc' : 'asc' }))}>
                              Committed {resvSort.key === 'committed' ? (resvSort.dir === 'asc' ? '▲' : '▼') : ''}
                            </button>
                          </th>
                          <th className="text-right py-2 px-3">
                            <button className="hover:underline" onClick={() => setResvSort((s) => ({ key: 'refunded', dir: s.key === 'refunded' && s.dir === 'asc' ? 'desc' : 'asc' }))}>
                              Refunded {resvSort.key === 'refunded' ? (resvSort.dir === 'asc' ? '▲' : '▼') : ''}
                            </button>
                          </th>
                          <th className="text-left py-2 pl-3">
                            <button className="hover:underline" onClick={() => setResvSort((s) => ({ key: 'status', dir: s.key === 'status' && s.dir === 'asc' ? 'desc' : 'asc' }))}>
                              Status {resvSort.key === 'status' ? (resvSort.dir === 'asc' ? '▲' : '▼') : ''}
                            </button>
                          </th>
                          <th className="text-left py-2 pl-3">
                            <button className="hover:underline" onClick={() => setResvSort((s) => ({ key: 'expires_at', dir: s.key === 'expires_at' && s.dir === 'asc' ? 'desc' : 'asc' }))}>
                              Expires {resvSort.key === 'expires_at' ? (resvSort.dir === 'asc' ? '▲' : '▼') : ''}
                            </button>
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {(reservationsFiltered || []).map((r) => (
                          <tr key={r.reservation_key} className="border-t">
                            <td className="py-2 pr-3 font-mono text-xs" title={r.envelope_id}>{r.envelope_id}</td>
                            <td className="py-2 px-3 text-right">{r.reserved}</td>
                            <td className="py-2 px-3 text-right">{r.committed}</td>
                            <td className="py-2 px-3 text-right">{r.refunded}</td>
                            <td className="py-2 pl-3">
                              <Badge variant={r.status === 'active' ? 'secondary' : (r.status === 'committed' ? 'default' : r.status === 'refunded' ? 'outline' : 'outline')} className="capitalize">
                                {r.status}
                              </Badge>
                            </td>
                            <td className="py-2 pl-3 text-xs text-muted-foreground">{new Date(r.expires_at).toLocaleString()}</td>
                          </tr>
                        ))}
                        {(!reservationsFiltered || reservationsFiltered.length === 0) && (
                          <tr>
                            <td colSpan={6} className="py-3 text-sm text-muted-foreground">No reservations yet.</td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                )}
              </CardContent>
            </Card>
          )}

          {/* AI Optimization Recommendations */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-purple-400" />
                AI Optimizations
              </CardTitle>
              <CardDescription>
                Recommended improvements for AI visibility
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                {acsRecs.isLoading && (
                  <div className="space-y-2" aria-label="Loading AI recommendations">
                    {Array.from({ length: 3 }).map((_, i) => (
                      <div key={i} className="h-12 w-full bg-muted/60 rounded animate-pulse" />
                    ))}
                  </div>
                )}
                {(acsRecs.data?.recommendations || []).map((rec) => (
                  <div key={rec.id} className="p-3 rounded-lg bg-background/30 text-sm">
                    <div className="flex items-start gap-2">
                      <CheckCircle className="h-4 w-4 text-emerald-400 mt-0.5 flex-shrink-0" />
                      <span>{rec.title}</span>
                      <Badge variant="outline" className="ml-auto">{rec.priority}</Badge>
                    </div>
                  </div>
                ))}
                {(!acsRecs.data || (acsRecs.data?.recommendations || []).length === 0) && (
                  <div className="text-sm text-muted-foreground">No recommendations yet.</div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Recent Scans */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <TrendingUp className="h-5 w-5 text-primary" /> Recent Scans
          </CardTitle>
          <CardDescription>Latest and in-progress scans with quick actions</CardDescription>
        </CardHeader>
        <CardContent>
          {recent.isLoading && (
            <div className="space-y-2" aria-label="Loading recent scans">
              {Array.from({ length: 3 }).map((_, i) => (
                <div key={i} className="h-12 w-full bg-muted rounded animate-pulse" />
              ))}
            </div>
          )}
          {recent.data && (recent.data.scans || []).slice(0, 5).map((s, idx) => (
            <div key={`scan-${s.scan_id}-${idx}`} className="flex items-center justify-between p-3 rounded-lg bg-background/50 mb-2">
              <div className="flex items-center gap-4">
                {(() => {
                  const idStr = String(s.scan_id ?? '');
                  const shortId = idStr.slice(0, 8);
                  const ts = s.created_at
                    ? new Date(s.created_at).toLocaleString(undefined, {
                        month: 'short',
                        day: 'numeric',
                        year: 'numeric',
                        hour: '2-digit',
                        minute: '2-digit',
                      })
                    : '';
                  return (
                    <>
                      <Badge variant="outline">{shortId}</Badge>
                      <span className="text-sm font-medium">{`${ts} • ${shortId}`}</span>
                    </>
                  );
                })()}
                <RecentScanRow scanId={s.scan_id} status={String(s.status || '').toLowerCase()} />
              </div>
              <div className="flex items-center gap-2">
                {String(s.status || '').toLowerCase() === 'failed' && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={async () => {
                      try {
                        const st = await api.scans.status(projectIdNum, s.scan_id);
                        const resp = await createScan.mutateAsync({ projectId: projectIdNum, scanType: st.data?.scan_type || 'standard', target: st.data?.target_url || 'https://app-martechengine.com' }) as AxiosResponse<ScanAccepted>;
                        const sid = resp?.data?.scan_id;
                        toast({ title: 'Retry started', description: sid ? `New Scan ID: ${sid}` : 'Redirecting…' });
                        if (sid) router.replace(`/${projectIdNum}/dcs-acs/audit-dashboard?scanId=${sid}`);
                      } catch (e: unknown) {
                        toast({ title: 'Retry failed', description: e instanceof Error ? e.message : String(e), variant: 'destructive' });
                      }
                    }}
                  >Retry</Button>
                )}
                {['running','running_subtasks','aggregating','queued','reserving_credits'].includes(String(s.status || '').toLowerCase()) && (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={async () => {
                      try {
                        await cancelScan.mutateAsync({ projectId: projectIdNum, scanId: s.scan_id });
                        toast({ title: 'Cancel requested', description: `Scan ${s.scan_id}` });
                        recent.refetch();
                      } catch (e: unknown) {
                        toast({ title: 'Cancel failed', description: e instanceof Error ? e.message : String(e), variant: 'destructive' });
                      }
                    }}
                  >Cancel</Button>
                )}
                <Button variant="outline" size="sm" onClick={() => {
                  console.log('Opening scan:', s.scan_id, 'for project:', projectIdNum);
                  router.replace(`/${projectIdNum}/dcs-acs/audit-dashboard?scanId=${s.scan_id}`);
                }}>Open</Button>
              </div>
            </div>
          ))}
          {recent.data && (recent.data.scans || []).length === 0 && (
            <div className="text-sm text-muted-foreground">No scans yet. Run a Quick or Deep audit to get started.</div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default AuditDashboard;
