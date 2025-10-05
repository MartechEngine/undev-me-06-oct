'use client';

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { 
  TrendingUp, 
  TrendingDown, 
  Activity, 
  Search, 
  AlertTriangle,
  CheckCircle,
  Clock,
  BarChart3,
  Loader2
} from 'lucide-react';
import { Progress } from '@/components/ui/progress';
import { useRouteParams } from '@/lib/useRouteParams';
import React from 'react';
import { useLatestScanSummary, useRecentScans, useLatestDCSIssues, useRankTrackerStats, useCreditBalance, useScanSummary, useCancelScan } from '@/hooks/useApi';
import { useDashboardEvents } from '@/lib/sse';
import { useToast } from '@/components/ui/use-toast';
import { useQueryClient } from '@tanstack/react-query';
import PageTitle from "@/components/common/PageTitle";
import DataReuseChips, { DataChip } from '@/components/common/DataReuseChips';

export default function DashboardPage() {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = Number(projectId);

  const { data: summaryRaw, isLoading: summaryLoading, error: summaryError } = useLatestScanSummary(projectIdNum || 0);
  const [summaryOverride, setSummaryOverride] = React.useState<typeof summaryRaw>();
  const [selectedScanId, setSelectedScanId] = React.useState<'LATEST' | string>('LATEST');
  const { data: selectedSummary } = useScanSummary(String(selectedScanId), projectIdNum || 0, { enabled: selectedScanId !== 'LATEST' });
  const baseSummarySource = summaryOverride ?? summaryRaw;
  const summarySource = selectedScanId !== 'LATEST' ? selectedSummary : baseSummarySource;
  const { data: creditBalance } = useCreditBalance();
  
  // DEBUG: Log the summary data to help diagnose issues
  React.useEffect(() => {
    console.log('[Dashboard Debug]', {
      projectId: projectIdNum,
      summaryRaw,
      summaryLoading,
      summaryError,
      status: (summaryRaw as unknown as { status?: string })?.status,
      scan_id: (summaryRaw as unknown as { scan_id?: string })?.scan_id,
    });
  }, [projectIdNum, summaryRaw, summaryLoading, summaryError]);
  
  const summary = React.useMemo(() => {
    if (!summarySource) return summarySource;

    const pickNumber = (...candidates: unknown[]): number | undefined => {
      for (const candidate of candidates) {
        if (typeof candidate === 'number' && Number.isFinite(candidate)) {
          return candidate;
        }
      }
      return undefined;
    };

    const stats = ((summarySource as unknown as { stats?: Record<string, unknown> }).stats) ?? {};
    const envelopeScores = ((summarySource as unknown as { scores?: Record<string, unknown> }).scores) ?? {};

    const overallScore = pickNumber(
      summarySource.dcs_scores?.overall_score,
      (summarySource.dcs_scores as unknown as { overall?: number })?.overall,
      envelopeScores['overall_score'],
      envelopeScores['overall'],
      stats['overall_score'],
      stats['dcs']
    ) ?? 0;

    const creditsSpent = pickNumber(
      summarySource.cost_summary?.credits_spent,
      stats['credits_spent'],
      stats['credits_used']
    ) ?? 0;

    const creditsSaved = pickNumber(
      summarySource.cost_summary?.credits_saved,
      stats['credits_saved']
    ) ?? 0;

    const pagesAnalyzed = pickNumber(
      summarySource.pages_analyzed,
      stats['pages_analyzed'],
      stats['total_pages'],
      stats['crawlable_pages']
    ) ?? 0;

    const totalIssues = pickNumber(
      summarySource.total_issues,
      stats['total_issues']
    ) ?? 0;

    const criticalIssues = pickNumber(
      summarySource.critical_issues,
      stats['critical_issues']
    ) ?? 0;

    const normalizedDcsScores = summarySource.dcs_scores
      ? {
          ...summarySource.dcs_scores,
          overall_score: overallScore,
          trend: summarySource.dcs_scores.trend ?? (typeof envelopeScores['trend'] === 'string' ? (envelopeScores['trend'] as string) : 'stable'),
        }
      : {
          overall_score: overallScore,
          trend: typeof envelopeScores['trend'] === 'string' ? (envelopeScores['trend'] as string) : 'stable',
          pillars: [],
          catalog_version: 'unknown',
          catalog_checksum: 'unknown',
        };

    return {
      ...summarySource,
      dcs_scores: normalizedDcsScores,
      pages_analyzed: pagesAnalyzed,
      total_issues: totalIssues,
      critical_issues: criticalIssues,
      cost_summary: {
        credits_spent: creditsSpent,
        credits_saved: creditsSaved,
        api_calls_made: summarySource.cost_summary?.api_calls_made ?? (pickNumber(stats['api_calls_made']) ?? 0),
        cache_hits: summarySource.cost_summary?.cache_hits ?? (pickNumber(stats['cache_hits']) ?? 0),
      },
    };
  }, [summarySource]);
  const { data: recentRaw } = useRecentScans(projectIdNum || 0);
  const [recentOverride, setRecentOverride] = React.useState<typeof recentRaw>();
  const recent = recentOverride ?? recentRaw;
  const { data: latestIssues } = useLatestDCSIssues(projectIdNum || 0);
  const { data: rankStatsRaw } = useRankTrackerStats(projectIdNum || 0);
  const [rankStatsOverride, setRankStatsOverride] = React.useState<typeof rankStatsRaw>();
  const rankStats = rankStatsOverride ?? rankStatsRaw;
  // Typed projection for rank stats top keywords to avoid `any` usage
  type TopKeyword = { keyword: string; delta?: number };
  const topKeywords: TopKeyword[] = Array.isArray((rankStats as unknown as { top_keywords?: TopKeyword[] })?.top_keywords)
    ? (rankStats as unknown as { top_keywords: TopKeyword[] }).top_keywords
    : [];
  const { toast } = useToast();
  const queryClient = useQueryClient();
  const [live, setLive] = React.useState(false);
  const [scanEstimator, setScanEstimator] = React.useState<DataChip[]>([]);
  const [rankEstimator, setRankEstimator] = React.useState<DataChip[]>([]);
  const [progressState, setProgressState] = React.useState<{ scanId?: string; stage?: string; percent?: number; etaSeconds?: number } | null>(null);
  const cancelScan = useCancelScan();
  useDashboardEvents(String(projectIdNum || ''), {
    withCredentials: true,
    onMessage: (evt) => {
      if (!live) setLive(true);
      const type = String(evt.event || '').toUpperCase();
      type ManagerEnvelope = { event_id?: string; correlation_id?: string; event_type?: string; project_id?: number; timestamp?: string; data?: unknown };
      const payload = evt.data as ManagerEnvelope | unknown;
      // Backend envelope: { event_id, correlation_id, event_type, project_id, timestamp, data }
      const data: unknown = (payload && typeof payload === 'object' && 'data' in (payload as Record<string, unknown>))
        ? (payload as { data?: unknown }).data
        : payload;
      if (type === 'BUDGET_UPDATED' || type === 'BALANCE_UPDATED' || type === 'balance_updated') {
        let balance: number | undefined = undefined;
        if (data && typeof data === 'object' && 'balance' in (data as Record<string, unknown>)) {
          const b = (data as { balance?: unknown }).balance;
          balance = typeof b === 'number' ? b : undefined;
        }
        toast({ title: 'Credits Updated', description: typeof balance === 'number' ? `New balance: ${balance}` : 'Your credits have been updated.' });
        queryClient.invalidateQueries({ queryKey: ['credits'] });
      }
      // Live refresh summary and recent scans on scan events
      // CRITICAL FIX: Add delay for SCAN_COMPLETED to allow backend to persist data
      if (type === 'SCAN_COMPLETED' || type === 'scan_completed') {
        // Wait 1 second before invalidating to ensure aggregation worker has committed data
        setTimeout(() => {
          queryClient.invalidateQueries({ queryKey: ['dcs', 'summary', 'latest', projectIdNum || 0] });
          queryClient.invalidateQueries({ queryKey: ['scans', 'recent', projectIdNum || 0] });
        }, 1000);
      } else if (type === 'SCAN_STARTED' || type === 'SCAN_FAILED' || type === 'STAGE_CHANGED' || type === 'PROGRESS_UPDATE' || type === 'scan_failed' || type === 'stage_changed') {
        queryClient.invalidateQueries({ queryKey: ['dcs', 'summary', 'latest', projectIdNum || 0] });
        queryClient.invalidateQueries({ queryKey: ['scans', 'recent', projectIdNum || 0] });
      }
      // Real-time progress from typed events
      const d = (data && typeof data === 'object') ? (data as Record<string, unknown>) : {};
      const scanId = String((d.scan_id ?? d.scanId ?? '')) || undefined;
      const stage = typeof d.stage === 'string' ? d.stage : (typeof d.status === 'string' ? d.status : undefined);
      const pickNum = (...vals: unknown[]) => {
        for (const v of vals) {
          if (typeof v === 'number' && Number.isFinite(v)) return v as number;
        }
        return undefined;
      };
      const percent = pickNum(d.progress_percent, d.percent, d.progress, d.percentage);
      const etaSeconds = pickNum(d.eta_seconds, d.eta, (d as { eta_ms?: number })?.eta_ms ? ((d as { eta_ms: number }).eta_ms / 1000) : undefined);
      if (type === 'SCAN_STARTED' || type === 'scan_started') {
        setProgressState({ scanId, stage: stage ?? 'queued', percent: 0, etaSeconds });
      }
      if (type === 'STAGE_CHANGED' || type === 'stage_changed') {
        setProgressState(prev => ({ ...(prev ?? {}), scanId: scanId ?? prev?.scanId, stage, percent: prev?.percent, etaSeconds: prev?.etaSeconds }));
      }
      if (type === 'scan_progress' || type === 'SCAN_PROGRESS' || type === 'PROGRESS_UPDATE') {
        if (typeof percent === 'number') {
          const clamped = Math.max(0, Math.min(99, Math.round(percent)));
          setProgressState(prev => ({ ...(prev ?? {}), scanId: scanId ?? prev?.scanId, stage: stage ?? prev?.stage, percent: clamped, etaSeconds: etaSeconds ?? prev?.etaSeconds }));
        }
      }
      if (type === 'SCAN_COMPLETED' || type === 'scan_completed' || type === 'SCAN_FAILED' || type === 'scan_failed') {
        setProgressState(null);
      }
      // Rank tracker related events (if emitted) should refresh stats
      if (type === 'RANK_CHECK_COMPLETED' || type === 'RANK_CHECK_FAILED' || type === 'RANKING_UPDATED') {
        queryClient.invalidateQueries({ queryKey: ['rank-tracker', 'stats', projectIdNum || 0] });
      }
      if (data && typeof data === 'object') {
        const envelope = data as { summary?: typeof summaryRaw; recent_scans?: typeof recentRaw; scans?: typeof recentRaw; rank_stats?: typeof rankStatsRaw };
        if (envelope.summary) {
          setSummaryOverride(envelope.summary);
        }
        if (envelope.recent_scans || envelope.scans) {
          const recentPayload = envelope.recent_scans ?? envelope.scans;
          setRecentOverride(recentPayload as typeof recentRaw);
        }
        if (envelope.rank_stats) {
          setRankStatsOverride(envelope.rank_stats);
        }
      }

      if (type === 'SCAN_ESTIMATE_REFRESHED') {
        const dataArray = Array.isArray(data) ? data : [];
        const chips = dataArray.map((entry: unknown, idx: number): DataChip => {
          if (entry && typeof entry === 'object') {
            const e = entry as { label?: string; ttl_minutes?: number; credits_saved?: number; credits_spent?: number; stale_since_minutes?: number };
            const delta = typeof e.credits_saved === 'number' ? e.credits_saved : typeof e.credits_spent === 'number' ? -e.credits_spent : undefined;
            return {
              id: `scan-est-${idx}`,
              label: e.label ?? 'Cached Result',
              ttlMinutes: typeof e.ttl_minutes === 'number' ? e.ttl_minutes : undefined,
              creditDelta: delta,
              staleSinceMinutes: typeof e.stale_since_minutes === 'number' ? e.stale_since_minutes : undefined,
              status: typeof e.ttl_minutes === 'number' && e.ttl_minutes <= 0 ? 'expired' : undefined,
              description: 'Latest scan estimate',
            };
          }
          return {
            id: `scan-est-${idx}`,
            label: 'Cached Result',
            description: 'Latest scan estimate',
          };
        });
        setScanEstimator(chips);
      }
      if (type === 'RANK_ESTIMATE_REFRESHED') {
        const dataArray = Array.isArray(data) ? data : [];
        const chips = dataArray.map((entry: unknown, idx: number): DataChip => {
          if (entry && typeof entry === 'object') {
            const e = entry as { label?: string; ttl_minutes?: number; credits_saved?: number; credits_spent?: number; stale_since_minutes?: number };
            const delta = typeof e.credits_saved === 'number' ? e.credits_saved : typeof e.credits_spent === 'number' ? -e.credits_spent : undefined;
            return {
              id: `rank-est-${idx}`,
              label: e.label ?? 'Rank Cache',
              ttlMinutes: typeof e.ttl_minutes === 'number' ? e.ttl_minutes : undefined,
              creditDelta: delta,
              staleSinceMinutes: typeof e.stale_since_minutes === 'number' ? e.stale_since_minutes : undefined,
              status: typeof e.ttl_minutes === 'number' && e.ttl_minutes <= 0 ? 'expired' : undefined,
              description: 'Rank tracker estimate',
            };
          }
          return {
            id: `rank-est-${idx}`,
            label: 'Rank Cache',
            description: 'Rank tracker estimate',
          };
        });
        setRankEstimator(chips);
      }
    },
  });

  // Derive active running scan from recent scans
  const runningScan = React.useMemo(() => {
    const list = Array.isArray((recent as unknown as { scans?: Array<{ scan_id?: string; status?: string; started_at?: string; created_at?: string }> })?.scans)
      ? ((recent as unknown as { scans: Array<{ scan_id?: string; status?: string; started_at?: string; created_at?: string }> }).scans)
      : [];
    const isRunning = (s: { status?: string }) => ['running','running_subtasks','aggregating','queued','reserving_credits']
      .includes(String(s.status || '').toLowerCase());
    return list.find(isRunning);
  }, [recent]);

  const stageLabel = React.useMemo(() => {
    const raw = String(progressState?.stage || runningScan?.status || '').toLowerCase();
    if (!raw) return undefined;
    if (raw === 'queued' || raw === 'reserving_credits') return 'Queued';
    if (raw === 'running' || raw === 'running_subtasks') return 'Running';
    if (raw === 'aggregating') return 'Aggregating';
    return raw.replace(/_/g, ' ');
  }, [progressState?.stage, runningScan?.status]);

  const progressApprox = React.useMemo(() => {
    if (typeof progressState?.percent === 'number') return progressState.percent;
    const raw = String(runningScan?.status || '').toLowerCase();
    switch (raw) {
      case 'queued':
      case 'reserving_credits':
        return 10;
      case 'running':
        return 45;
      case 'running_subtasks':
        return 65;
      case 'aggregating':
        return 85;
      default:
        return 20;
    }
  }, [progressState?.percent, runningScan?.status]);

  const elapsedText = React.useMemo(() => {
    const ts = (runningScan as unknown as { started_at?: string; created_at?: string })?.started_at
      || (runningScan as unknown as { started_at?: string; created_at?: string })?.created_at;
    const started = ts ? new Date(ts) : null;
    if (!started) return '';
    const ms = Date.now() - started.getTime();
    const mins = Math.max(0, Math.floor(ms / 60000));
    if (mins < 1) return 'just now';
    if (mins < 60) return `${mins}m elapsed`;
    const hrs = Math.floor(mins / 60);
    return `${hrs}h ${mins % 60}m elapsed`;
  }, [runningScan]);

  const etaText = React.useMemo(() => {
    const secs = typeof progressState?.etaSeconds === 'number' ? progressState.etaSeconds : undefined;
    if (!secs || secs <= 0) return '';
    const minutes = Math.ceil(secs / 60);
    if (minutes < 60) return `~${minutes}m remaining`;
    const hrs = Math.floor(minutes / 60);
    return `~${hrs}h ${minutes % 60}m remaining`;
  }, [progressState?.etaSeconds]);

  React.useEffect(() => {
    if (!scanEstimator.length && summary?.cost_summary) {
      const saved = Number(summary.cost_summary.credits_saved ?? 0);
      const spent = Number(summary.cost_summary.credits_spent ?? 0);
      const chips: DataChip[] = [
        {
          id: 'scan-fresh-estimate',
          label: 'Fresh Scan',
          creditDelta: -spent,
          ttlMinutes: 0,
          status: 'expired',
          description: 'Estimated credits for running a fresh audit',
        },
      ];
      if (saved > 0) {
        chips.unshift({
          id: 'scan-cache-saved',
          label: 'Cache Savings',
          creditDelta: saved,
          ttlMinutes: 120,
          status: 'fresh',
          description: 'Credits saved using cached analyzer results',
        });
      }
      setScanEstimator(chips);
    }
  }, [summary?.cost_summary, scanEstimator.length]);

  React.useEffect(() => {
    if (!rankEstimator.length && rankStats) {
      const chips: DataChip[] = [];
      chips.push({
        id: 'rank-refresh',
        label: 'Refresh Keywords',
        creditDelta: typeof rankStats?.active_keywords === 'number' ? -(rankStats.active_keywords * 2) : undefined,
        ttlMinutes: 0,
        status: 'expired',
        description: 'Estimated credits to refresh tracked keywords',
      });
      setRankEstimator(chips);
    }
  }, [rankStats, rankEstimator.length]);

  React.useEffect(() => {
    if (summaryOverride && summaryRaw && summaryOverride !== summaryRaw) {
      setSummaryOverride(undefined);
    }
  }, [summaryRaw, summaryOverride]);

  React.useEffect(() => {
    if (recentOverride && recentRaw && recentOverride !== recentRaw) {
      setRecentOverride(undefined);
    }
  }, [recentRaw, recentOverride]);

  React.useEffect(() => {
    if (rankStatsOverride && rankStatsRaw && rankStatsOverride !== rankStatsRaw) {
      setRankStatsOverride(undefined);
    }
  }, [rankStatsRaw, rankStatsOverride]);

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page Header */}
      <div>
        <PageTitle subtitle="Overview of your recent scans, top issues, and activity">
          Dashboard
        </PageTitle>
        {live && (
          <div className="mt-2 inline-flex items-center gap-2 text-xs px-2 py-1 rounded-full bg-emerald-500/10 text-emerald-300 border border-emerald-500/20">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-400 animate-pulse" />
            Live updates connected
          </div>
        )}
        {/* Scan Context Selector (Dashboard-only) */}
        <div className="mt-3 flex flex-col gap-1">
          <div className="flex items-center gap-2">
            <span className="text-xs text-muted-foreground">Scan Context:</span>
            <select
              className="h-8 rounded-md border bg-background px-2 text-sm"
              value={selectedScanId}
              onChange={(e) => setSelectedScanId(e.target.value as 'LATEST' | string)}
              aria-label="Select scan context for dashboard"
            >
              <option value="LATEST">Latest</option>
              {((Array.isArray((recent as unknown as { scans?: Array<Record<string, unknown>> })?.scans)
                ? (recent as unknown as { scans: Array<Record<string, unknown>> }).scans
                : []) as Array<Record<string, unknown>>)
                .slice(0, 10)
                .map((s, idx) => {
                  const id = String((s as { scan_id?: unknown })?.scan_id ?? idx);
                  const created = (s as { created_at?: string })?.created_at;
                  const ts = created ? new Date(created).toLocaleString() : '';
                  const shortId = id ? String(id).slice(0, 8) : '';
                  return (
                    <option key={`${id}-${idx}`} value={id}>{`${ts} • ${shortId}`}</option>
                  );
                })}
            </select>
          </div>
          {selectedScanId !== 'LATEST' && (
            <div className="text-xs text-muted-foreground">
              Viewing an older scan in Dashboard only. Other pages continue to show latest data.
            </div>
          )}
        </div>
      </div>

      {/* Scan In Progress Banner */}
      {runningScan && (
        <Card className="glass-card border-primary/30 bg-primary/5">
          <CardContent className="p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Loader2 className="h-4 w-4 animate-spin text-primary" />
                <span className="text-sm font-medium text-primary">Scan in progress</span>
                {stageLabel && (
                  <span className="text-xs text-muted-foreground">• {stageLabel}</span>
                )}
                {elapsedText && (
                  <span className="text-xs text-muted-foreground">• {elapsedText}</span>
                )}
                {etaText && (
                  <span className="text-xs text-muted-foreground">• {etaText}</span>
                )}
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={async () => {
                    const sid = String((runningScan as { scan_id?: string }).scan_id ?? progressState?.scanId ?? '');
                    if (!sid) return;
                    try {
                      await cancelScan.mutateAsync({ projectId: projectIdNum || 0, scanId: sid });
                      toast({ title: 'Cancel requested', description: `Scan ${sid}` });
                      queryClient.invalidateQueries({ queryKey: ['scans', 'recent', projectIdNum || 0] });
                    } catch (e: unknown) {
                      const msg = e instanceof Error ? e.message : String(e);
                      toast({ title: 'Cancel failed', description: msg, variant: 'destructive' });
                    }
                  }}
                  disabled={cancelScan.isPending}
                >
                  Cancel
                </Button>
                <Button variant="outline" size="sm" asChild>
                  <a href={`/${projectId}/dcs-acs/audit-dashboard?scanId=${String((runningScan as { scan_id?: string }).scan_id ?? progressState?.scanId ?? '')}`} title="Open Command Center">
                    Open
                  </a>
                </Button>
              </div>
            </div>
            <div className="pt-1">
              <Progress value={progressApprox} className="h-2" />
            </div>
          </CardContent>
        </Card>
      )}

      {/* Primary CTA Bar */}
      <div className="flex flex-col xl:flex-row gap-4">
        <Card className="flex-1 glass-card border-white/10">
          <CardHeader className="pb-3">
            <CardTitle className="flex items-center justify-between text-sm font-semibold">
              Audit Quick Actions
              <span className="text-xs font-normal text-muted-foreground">
                Balance: {typeof creditBalance?.balance === 'number' ? creditBalance.balance.toLocaleString() : '—'} credits
              </span>
            </CardTitle>
            <CardDescription>Estimate credits and reuse cached results before launching a new audit.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex flex-wrap gap-2">
              <Button asChild className="bg-primary hover:bg-primary/90">
                <a href={`/${projectId}/dcs-acs/audit-dashboard`} title="Run a new technical audit">
                  <Activity className="h-4 w-4 mr-2" /> Run New Audit
                </a>
              </Button>
              <Button variant="outline" asChild className="glass-button">
                <a href={`/${projectId}/dcs-acs/competitive-snapshot`} title="Analyze competitors">
                  <BarChart3 className="h-4 w-4 mr-2" /> Analyze Competitor
                </a>
              </Button>
            </div>
            <DataReuseChips items={scanEstimator} />
          </CardContent>
        </Card>
        <Card className="flex-1 glass-card border-white/10">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm font-semibold">Rank Tracking</CardTitle>
            <CardDescription>Preview keyword refresh costs and cached coverage before launching updates.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex flex-wrap gap-2">
              <Button variant="outline" asChild className="glass-button">
                <a href={`/${projectId}/seo-toolkit/rank-tracker`} title="Track new keywords">
                  <Search className="h-4 w-4 mr-2" /> Track New Keywords
                </a>
              </Button>
              <Button variant="outline" asChild className="glass-button">
                <a href={`/${projectId}/content-toolkit/ai-writer`} title="Create content with AI">
                  <TrendingUp className="h-4 w-4 mr-2" /> Create Content
                </a>
              </Button>
            </div>
            <DataReuseChips items={rankEstimator} />
          </CardContent>
        </Card>
      </div>

      {/* Loading State */}
      {summaryLoading && (
        <Card className="glass-card border-white/10">
          <CardContent className="p-8 text-center">
            <Loader2 className="h-8 w-8 animate-spin mx-auto mb-4 text-primary" />
            <p className="text-muted-foreground">Loading scan data...</p>
          </CardContent>
        </Card>
      )}

      {/* Error State */}
      {summaryError && !summaryLoading && (
        <Card className="glass-card border-red-500/20">
          <CardContent className="p-8 text-center">
            <AlertTriangle className="h-8 w-8 mx-auto mb-4 text-red-400" />
            <p className="text-red-400 mb-2">Failed to load scan data</p>
            <p className="text-xs text-muted-foreground">{String(summaryError)}</p>
          </CardContent>
        </Card>
      )}

      {/* First‑Run Onboarding (no latest scan) */}
      {!summaryLoading && !summaryError && (summary as unknown as { status?: string })?.status === 'not_found' && (
        <Card className="glass-card border-white/10">
          <CardHeader>
            <CardTitle>Welcome! Let's get your first results</CardTitle>
            <CardDescription>
              We couldn't find any completed scans for this project yet. Run a new audit or start tracking keywords to populate your dashboard.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex flex-col sm:flex-row gap-2">
              <Button asChild className="bg-primary hover:bg-primary/90">
                <a href={`/${projectId}/dcs-acs/audit-dashboard`}>
                  <Activity className="h-4 w-4 mr-2" /> Run Your First Audit
                </a>
              </Button>
              <Button asChild variant="outline" className="glass-button">
                <a href={`/${projectId}/seo-toolkit/rank-tracker`}>
                  <Search className="h-4 w-4 mr-2" /> Track Keywords
                </a>
              </Button>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Key Metrics */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4" aria-busy={!summary}>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">DCS Score</CardTitle>
            <BarChart3 className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold" aria-label={`DCS score ${Number(summary?.dcs_scores?.overall_score ?? 0)}`}>{Number(summary?.dcs_scores?.overall_score ?? 0)}</div>
            <div className="mt-2" aria-label="DCS score gauge" title={`DCS score gauge: ${Number(summary?.dcs_scores?.overall_score ?? 0)} out of 100`}>
              <Progress value={Math.max(0, Math.min(100, Number(summary?.dcs_scores?.overall_score ?? 0)))} className="h-2" />
            </div>
            <p className="text-xs text-muted-foreground mt-2" title={`Trend: ${String(summary?.dcs_scores?.trend || '—')}`} aria-label={`Trend ${String(summary?.dcs_scores?.trend || 'neutral')}`}>
              {(summary?.dcs_scores?.trend || '').toLowerCase() === 'down' ? (
                <>
                  <TrendingDown className="inline h-3 w-3 mr-1" />
                  trend down
                </>
              ) : (
                <>
                  <TrendingUp className="inline h-3 w-3 mr-1" />
                  trend up/neutral
                </>
              )}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Issues</CardTitle>
            <AlertTriangle className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{summary?.total_issues ?? 0}</div>
            <p className="text-xs text-muted-foreground">
              <TrendingDown className="inline h-3 w-3 mr-1" />
              critical: {summary?.critical_issues ?? 0}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Pages Analyzed</CardTitle>
            <Search className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{summary?.pages_analyzed ?? 0}</div>
            <p className="text-xs text-muted-foreground">
              Last scan: {summary?.created_at ? new Date(summary.created_at).toLocaleString() : '—'}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Credits Used</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{summary?.cost_summary?.credits_spent ?? 0}</div>
            <p className="text-xs text-muted-foreground">
              Saved: {summary?.cost_summary?.credits_saved ?? 0}
            </p>
          </CardContent>
        </Card>

        {/* Rank Tracker Summary */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Rank Tracker</CardTitle>
            <BarChart3 className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{rankStats?.active_keywords ?? 0} active</div>
            <p className="text-xs text-muted-foreground">
              Total: {rankStats?.total_keywords ?? 0} · Avg pos: {typeof rankStats?.average_position === 'number' ? rankStats?.average_position.toFixed(1) : '—'}
            </p>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 md:grid-cols-2" aria-busy={!recent}>
        {/* Recent Scans */}
        <Card>
          <CardHeader>
            <CardTitle>Recent Scans</CardTitle>
            <CardDescription>
              Your latest website audits and their status
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {/* Loading skeletons */}
            {!recent && (
              <div className="space-y-3">
                {[0,1,2].map((i) => (
                  <div key={i} className="flex items-center justify-between">
                    <div className="flex items-center space-x-3">
                      <div className="h-4 w-4 rounded-full bg-muted animate-pulse" />
                      <div>
                        <div className="h-3 w-24 bg-muted rounded animate-pulse" />
                        <div className="mt-1 h-3 w-32 bg-muted/60 rounded animate-pulse" />
                      </div>
                    </div>
                    <div className="h-5 w-16 bg-muted rounded animate-pulse" />
                  </div>
                ))}
              </div>
            )}

            {/* Empty state */}
            {recent && Array.isArray(recent.scans) && recent.scans.length === 0 && (
              <div className="text-sm text-muted-foreground">
                No scans yet. Start your first audit to see results here.
              </div>
            )}

            {(Array.isArray(recent?.scans) ? recent!.scans : []).slice(0, 3).map((s, idx) => {
              const isCompleted = String(s.status || '').toLowerCase() === 'completed';
              const isRunning = String(s.status || '').toLowerCase() === 'running';
              const idStr = String(s.scan_id ?? '');
              const shortId = idStr ? idStr.slice(0, 8) : '';
              const createdAt = s.created_at ? new Date(s.created_at).toLocaleString() : '';
              return (
                <div className="flex items-center justify-between" key={`${s.scan_id}-${idx}`}>
                  <div className="flex items-center space-x-3">
                    {isCompleted ? (
                      <CheckCircle className="h-4 w-4 text-green-400" />
                    ) : isRunning ? (
                      <Clock className="h-4 w-4 text-yellow-400" />
                    ) : (
                      <AlertTriangle className="h-4 w-4 text-muted-foreground" />
                    )}
                    <div>
                      <p className="text-sm font-medium">{createdAt} • {shortId}</p>
                      <p className="text-xs text-muted-foreground">Status: {String(s.status || '—')}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge 
                      variant={isCompleted ? 'secondary' : isRunning ? 'outline' : 'default'}
                      className={isCompleted ? 'bg-green-500/20 text-green-400 border-green-500/50' : 
                                isRunning ? 'bg-yellow-500/20 text-yellow-400 border-yellow-500/50' : 
                                'bg-blue-500/20 text-blue-400 border-blue-500/50'}
                    >
                      {s.status}
                    </Badge>
                    <Button variant="outline" size="sm" asChild>
                      <a href={`/${projectId}/dcs-acs/audit-dashboard?scanId=${s.scan_id}`}>Open</a>
                    </Button>
                    <Button variant="ghost" size="sm" onClick={() => setSelectedScanId(String(s.scan_id))}>
                      View in Dashboard
                    </Button>
                  </div>
                </div>
              );
            })}

            <Button variant="outline" className="w-full" asChild>
              <a href={`/${projectId}/dcs-acs/audit-dashboard`}>Start New Scan</a>
            </Button>
          </CardContent>
        </Card>

        {/* Top Issues */}
        <Card aria-busy={!latestIssues}>
          <CardHeader>
            <CardTitle>Top Issues</CardTitle>
            <CardDescription>
              Critical issues that need your attention
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {(latestIssues?.issues || []).slice(0,3).map((iss) => {
              const sev = String((iss as { severity?: string }).severity || (iss as { details?: Record<string, unknown> }).details?.['severity'] || '').toLowerCase();
              type BadgeVariant = 'default' | 'secondary' | 'destructive' | 'outline';
              const badgeVariant: BadgeVariant = (sev === 'critical' || sev === 'high') ? 'destructive' : (sev === 'medium' ? 'secondary' : 'outline');
              const details = (iss as { details?: Record<string, unknown> }).details;
              const affectedFromDetails = typeof details?.['affected_pages_count'] === 'number' ? (details['affected_pages_count'] as number) : 0;
              const affected = typeof (iss as { affected_pages_count?: unknown }).affected_pages_count === 'number'
                ? (iss as { affected_pages_count?: number }).affected_pages_count!
                : affectedFromDetails;
              return (
                <div className="flex items-start space-x-3" key={String(iss.id)}>
                  <AlertTriangle className="h-4 w-4 text-red-400 mt-1" />
                  <div className="flex-1">
                    <p className="text-sm font-medium">{iss.name || iss.title || `Issue ${iss.id}`}</p>
                    <p className="text-xs text-muted-foreground">{affected} pages affected</p>
                    <Badge 
                      variant={badgeVariant} 
                      className={`mt-1 ${sev === 'critical' || sev === 'high' ? 'bg-red-500/20 text-red-400 border-red-500/50' : 
                                 sev === 'medium' ? 'bg-yellow-500/20 text-yellow-400 border-yellow-500/50' : 
                                 'bg-blue-500/20 text-blue-400 border-blue-500/50'}`}
                    >
                      {iss.severity || 'low'}
                    </Badge>
                  </div>
                </div>
              );
            })}

            <Button variant="outline" className="w-full" asChild>
              <a href={`/${projectId}/dcs-acs/issues`}>View All Issues</a>
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* Top Keywords (placeholder) */}
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Top Keywords</CardTitle>
            <CardDescription>Recent winners and losers by position</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            {!rankStats && (
              <div className="space-y-2">
                {[0,1,2,3].map((i) => (
                  <div key={i} className="flex items-center justify-between">
                    <div className="h-3 w-40 bg-muted rounded animate-pulse" />
                    <div className="h-3 w-10 bg-muted/70 rounded animate-pulse" />
                  </div>
                ))}
              </div>
            )}

            {rankStats && topKeywords.length === 0 && (
              <div className="text-sm text-muted-foreground">
                No tracked keywords yet. Start tracking to populate this section.
              </div>
            )}

            {topKeywords.slice(0,5).map((kw, idx) => (
              <div key={idx} className="flex items-center justify-between p-2 rounded hover:bg-accent/40 transition-colors">
                <div className="flex items-center gap-2 min-w-0">
                  <span className="truncate text-sm font-medium" title={kw.keyword}>{kw.keyword}</span>
                </div>
                <div className="flex items-center gap-2">
                  {typeof kw.delta === 'number' && kw.delta >= 0 ? (
                    <Badge variant="secondary" className="text-emerald-400 border-emerald-500/50">
                      <TrendingUp className="h-3 w-3 mr-1" /> +{kw.delta}
                    </Badge>
                  ) : (
                    <Badge variant="outline" className="text-red-400 border-red-500/50">
                      <TrendingDown className="h-3 w-3 mr-1" /> {kw.delta}
                    </Badge>
                  )}
                  <Button variant="ghost" size="sm" className="glass-button" asChild aria-label={`Open in Rank Tracker: ${kw.keyword}`}>
                    <a href={`/${projectId}/seo-toolkit/rank-tracker`}>
                      View
                    </a>
                  </Button>
                  <Button variant="outline" size="sm" className="glass-button" aria-label={`Attach ${kw.keyword} to report`}>
                    Attach
                  </Button>
                </div>
              </div>
            ))}

            <div className="pt-2">
              <Button variant="outline" className="w-full" asChild>
                <a href={`/${projectId}/seo-toolkit/rank-tracker`}>Open Rank Tracker</a>
              </Button>
            </div>
          </CardContent>
        </Card>

        {/* Competitor Insights */}
        <Card>
          <CardHeader>
            <CardTitle>Competitor Insights</CardTitle>
            <CardDescription>High-level competitor movement</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="text-sm text-muted-foreground">Avg position vs top 3</div>
              <div className="text-sm font-medium">—</div>
            </div>
            <div className="flex items-center justify-between">
              <div className="text-sm text-muted-foreground">Keywords lost/gained</div>
              <div className="text-sm font-medium">—</div>
            </div>
            <div className="pt-2">
              <div className="flex gap-2">
                <Button variant="outline" className="flex-1 glass-button" asChild>
                  <a href={`/${projectId}/dcs-acs/competitive-snapshot`}>Competitive Snapshot</a>
                </Button>
                <Button variant="outline" className="flex-1 glass-button" asChild>
                  <a href={`/${projectId}/seo-toolkit/competitors`}>SEO Competitors</a>
                </Button>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
