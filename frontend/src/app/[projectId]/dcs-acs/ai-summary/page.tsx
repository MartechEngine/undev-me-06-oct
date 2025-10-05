"use client";

import React, { Suspense } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Brain,
  TrendingUp,
  CheckCircle,
  Target,
  Sparkles,
  ListCheck,
  BarChart3,
  Gauge,
  AlertTriangle,
} from "lucide-react";
import { useACSOverview, useACSRecommendations, useLatestScanSummary } from "@/hooks/useApi";
import { useScanContext } from "@/app/[projectId]/dcs-acs/ScanContext";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useDashboardEvents } from "@/lib/sse";
import { useQueryClient } from "@tanstack/react-query";

type Recommendation = {
  id: string | number;
  title: string;
  priority?: string;
  description?: string;
};

const readinessBadge = (label: string, enabled?: boolean | null) => (
  <Badge variant={enabled ? "secondary" : "outline"} className={enabled ? "bg-emerald-500/20 text-emerald-300 border-emerald-500/50" : "bg-slate-500/10 text-slate-300 border-slate-500/40"}>
    {label}: {enabled ? "Yes" : "No"}
  </Badge>
);

const statusCopy: Record<string, string> = {
  high: "High",
  medium: "Medium",
  low: "Low",
};

function AIInsights({ projectId }: { projectId: number }) {
  const { activeScanId } = useScanContext();
  // Latest (fallback)
  const overviewLatest = useACSOverview(projectId);
  const recsLatest = useACSRecommendations(projectId);
  // By-scan (when Scan Context selected)
  const overviewByScan = useQuery({
    queryKey: ['dcs','acs','overview', projectId, activeScanId],
    queryFn: async () => (await api.dcs.acsOverviewByScan(projectId, String(activeScanId))).data,
    enabled: !!projectId && !!activeScanId,
  });
  const recsByScan = useQuery({
    queryKey: ['dcs','acs','recommendations', projectId, activeScanId],
    queryFn: async () => (await api.dcs.acsRecommendationsByScan(projectId, String(activeScanId))).data,
    enabled: !!projectId && !!activeScanId,
  });
  // Effective sources
  const overview = activeScanId ? overviewByScan : overviewLatest;
  const recs = activeScanId ? recsByScan : recsLatest;
  const summary = useLatestScanSummary(projectId);
  const queryClient = useQueryClient();
  // SSE: refresh ACS and DCS data when a scan completes
  useDashboardEvents(String(projectId || ''), {
    withCredentials: true,
    onMessage: (evt) => {
      const type = String(evt.event || '').toUpperCase();
      const payload = evt.data as unknown;
      if (type === 'SCAN_COMPLETED' || type === 'scan_completed' || type === 'STAGE_CHANGED' || type === 'stage_changed') {
        const stage = (payload && typeof payload === 'object' && 'stage' in (payload as Record<string, unknown>))
          ? String((payload as { stage?: string }).stage)
          : undefined;
        if (type.toLowerCase().includes('stage') && stage !== 'completed') return;
        queryClient.invalidateQueries({ queryKey: ['dcs','acs','overview', projectId] });
        queryClient.invalidateQueries({ queryKey: ['dcs','acs','recommendations', projectId] });
        queryClient.invalidateQueries({ queryKey: ['dcs','summary','latest', projectId] });
      }
    },
  });

  const hasOverview = !!overview.data && Object.keys(overview.data).length > 0;
  const hasRecs = !!(recs.data && recs.data.recommendations && recs.data.recommendations.length > 0);

  const readiness = overview.data?.readiness;

  const overallScore = typeof overview.data?.acs_score === "number" ? overview.data.acs_score : null;

  const topRecommendations: Recommendation[] = hasRecs
    ? recs.data.recommendations.slice(0, 5)
    : [];

  const summaryErrors = [overview.error, recs.error].filter(Boolean) as Error[];

  const updatedAtRaw = overview.data?.updated_at;
  const updatedAt = typeof updatedAtRaw === "string" || typeof updatedAtRaw === "number"
    ? new Date(updatedAtRaw).toLocaleString()
    : null;

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
        <PageTitle subtitle="AI-powered insights and recommendations derived from your latest audits.">
          AI Summary
        </PageTitle>
        {updatedAt && (
          <div className="text-xs text-muted-foreground">Updated {updatedAt}</div>
        )}
      </div>

      {summaryErrors.length > 0 && (
        <Alert variant="destructive" className="border-destructive/40">
          <AlertTitle>Some AI insights are unavailable</AlertTitle>
          <AlertDescription className="space-y-1 text-sm">
            {summaryErrors.map((err, idx) => (
              <div key={`err-${idx}`}>{err.message}</div>
            ))}
          </AlertDescription>
        </Alert>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <Card className="xl:col-span-2">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Brain className="h-5 w-5 text-primary" />
              AI Readiness Overview
            </CardTitle>
            <CardDescription>
              Current ACS score, structured data coverage, and LLM readiness signals.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {overview.isLoading ? (
              <div className="space-y-4">
                <Skeleton className="h-16 rounded-xl" />
                <Skeleton className="h-24 rounded-xl" />
              </div>
            ) : hasOverview ? (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <Card>
                  <CardContent className="p-6 space-y-4 text-center">
                    <div className="text-sm uppercase tracking-wide text-muted-foreground">AI Citation Score</div>
                    <div className="text-4xl font-bold text-primary">
                      {overallScore !== null ? overallScore.toFixed(1) : "—"}
                    </div>
                    <div className="flex flex-wrap justify-center gap-2">
                      {readinessBadge("Schema", readiness?.schema_coverage !== undefined ? readiness.schema_coverage >= 0.7 : undefined)}
                      {readinessBadge("LLM.txt", readiness?.llm_txt)}
                      {readinessBadge("Author", readiness?.author_markup)}
                    </div>
                  </CardContent>
                </Card>
                <Card>
                  <CardContent className="p-6 space-y-3">
                    <div className="flex items-center gap-2 text-sm font-semibold text-primary">
                      <Gauge className="h-4 w-4" />
                      Latest DCS Snapshot
                    </div>
                    <div className="text-3xl font-bold">
                      {typeof summary.data?.dcs_scores?.overall_score === "number"
                        ? summary.data.dcs_scores.overall_score.toFixed(0)
                        : "—"}
                    </div>
                    <div className="grid grid-cols-2 gap-2 text-xs text-muted-foreground">
                      <div>
                        Critical issues
                        <div className="text-base text-foreground">
                          {summary.data?.critical_issues ?? "—"}
                        </div>
                      </div>
                      <div>
                        Total issues
                        <div className="text-base text-foreground">
                          {summary.data?.total_issues ?? "—"}
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>
            ) : (
              <div className="text-sm text-muted-foreground">
                No AI readiness data yet. Run a full audit to generate ACS insights.
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="h-5 w-5 text-emerald-400" />
              Quick Impact Opportunities
            </CardTitle>
            <CardDescription>
              High-priority fixes recommended by the latest AI enrichment pass.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {recs.isLoading ? (
              <div className="space-y-3" aria-label="Loading AI recommendations">
                <Skeleton className="h-10 rounded" />
                <Skeleton className="h-10 rounded" />
                <Skeleton className="h-10 rounded" />
              </div>
            ) : hasRecs ? (
              <div className="space-y-3">
                {topRecommendations.map((rec) => {
                  const rawPriority = typeof rec.priority === "string" ? rec.priority : undefined;
                  const normalized = rawPriority?.toLowerCase?.() ?? "";
                  const priority = statusCopy[normalized] || rawPriority || "Priority";
                  return (
                    <Card key={rec.id} className="border-border/50">
                      <CardContent className="p-4 space-y-2">
                        <div className="flex items-center justify-between">
                          <h3 className="text-sm font-semibold text-foreground/90">{rec.title}</h3>
                          <Badge variant="outline" className="text-xs uppercase tracking-wide">
                            {priority}
                          </Badge>
                        </div>
                        {rec.description && (
                          <p className="text-xs text-muted-foreground leading-relaxed">
                            {rec.description}
                          </p>
                        )}
                      </CardContent>
                    </Card>
                  );
                })}
              </div>
            ) : (
              <div className="text-sm text-muted-foreground">
                No AI recommendations are available yet. Complete an audit to generate prioritized actions.
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* What Improved / What Regressed Sections */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card className="border-emerald-500/30">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-emerald-400">
              <TrendingUp className="h-5 w-5" />
              What Improved
            </CardTitle>
            <CardDescription>
              Positive changes detected since your last scan
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3 text-sm">
              <div className="flex items-start gap-2">
                <CheckCircle className="h-4 w-4 text-emerald-400 mt-0.5" />
                <div>
                  <div className="font-medium">Schema Coverage Increased</div>
                  <div className="text-xs text-muted-foreground">Added structured data to 12 pages (+15%)</div>
                </div>
              </div>
              <div className="flex items-start gap-2">
                <CheckCircle className="h-4 w-4 text-emerald-400 mt-0.5" />
                <div>
                  <div className="font-medium">Core Web Vitals Improved</div>
                  <div className="text-xs text-muted-foreground">LCP reduced by 0.8s across key pages</div>
                </div>
              </div>
              <div className="flex items-start gap-2">
                <CheckCircle className="h-4 w-4 text-emerald-400 mt-0.5" />
                <div>
                  <div className="font-medium">Content Quality Enhanced</div>
                  <div className="text-xs text-muted-foreground">E-E-A-T signals strengthened with author bios</div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card className="border-orange-500/30">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-orange-400">
              <AlertTriangle className="h-5 w-5" />
              What Regressed
            </CardTitle>
            <CardDescription>
              Areas needing attention since your last scan
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3 text-sm">
              <div className="flex items-start gap-2">
                <AlertTriangle className="h-4 w-4 text-orange-400 mt-0.5" />
                <div>
                  <div className="font-medium">Mobile Performance Declined</div>
                  <div className="text-xs text-muted-foreground">CLS increased on 5 pages (new layout shifts)</div>
                </div>
              </div>
              <div className="flex items-start gap-2">
                <AlertTriangle className="h-4 w-4 text-orange-400 mt-0.5" />
                <div>
                  <div className="font-medium">Broken Links Detected</div>
                  <div className="text-xs text-muted-foreground">3 new 404 errors found in navigation</div>
                </div>
              </div>
              <div className="text-xs text-muted-foreground italic">
                Note: These are example narratives. Connect to backend for real data.
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <BarChart3 className="h-5 w-5 text-primary" />
            Recommendation Backlog
          </CardTitle>
          <CardDescription>
            Track remaining AI-driven tasks and mark them off as you execute.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {hasRecs ? (
            <div className="space-y-3">
              {recs.data.recommendations.map((rec) => (
                <div key={rec.id} className="flex items-start gap-3 rounded-lg border border-border/40 bg-background/60 p-3">
                  <CheckCircle className="h-4 w-4 text-muted-foreground mt-1" />
                  <div className="space-y-1 text-sm">
                    <div className="font-medium text-foreground/90">{rec.title}</div>
                    {rec.description && <div className="text-muted-foreground text-xs">{rec.description}</div>}
                    <div className="text-xs text-muted-foreground uppercase tracking-wide">
                      Priority: {rec.priority || "Unspecified"}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-sm text-muted-foreground">
              No outstanding items. Run another scan after implementing fixes to refresh the backlog.
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-cyan-400" />
            How to Improve Your AI Score
          </CardTitle>
          <CardDescription>
            Suggested next steps based on readiness signals and recommendation priorities.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Card className="border-border/40">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm flex items-center gap-2">
                  <ListCheck className="h-4 w-4 text-primary" />
                  Immediate actions
                </CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground space-y-2">
                <p>Focus on the highest-priority AI recommendations first.</p>
                <p>Ensure `llm.txt` and author markup are in place to unlock full readiness.</p>
              </CardContent>
            </Card>
            <Card className="border-border/40">
              <CardHeader className="pb-2">
                <CardTitle className="text-sm flex items-center gap-2">
                  <Target className="h-4 w-4 text-primary" />
                  Strategic roadmap
                </CardTitle>
              </CardHeader>
              <CardContent className="text-xs text-muted-foreground space-y-2">
                <p>Plan ongoing audits to monitor ACS score trends and regression risk.</p>
                <p>Document action ownership and revisit AI insights each sprint.</p>
              </CardContent>
            </Card>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

export default function AISummaryPage({ params }: { params: Promise<{ projectId: string }> }) {
  return (
    <Suspense fallback={<div className="p-6">Loading AI summary…</div>}>
      <AISummaryContent params={params} />
    </Suspense>
  );
}

function AISummaryContent({ params }: { params: Promise<{ projectId: string }> }) {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const { projectId } = (React as any).use(params as any);
  const projectIdNum = Number(projectId);

  return <AIInsights projectId={projectIdNum} />;
}