"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import {
  Brain,
  Shield,
  FileText,
  Code,
  Star,
  TrendingUp,
  CheckCircle,
  AlertCircle,
  Zap,
  ExternalLink,
  Loader2,
  Lightbulb,
} from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { useRouteParams } from "@/lib/useRouteParams";
import { useACSOverview, useACSRecommendations } from "@/hooks/useApi";
import { useDashboardEvents } from "@/lib/sse";
import { useQueryClient } from "@tanstack/react-query";

interface SchemaItem {
  type: string;
  coverage: number;
  pages?: number;
  status?: string;
}

interface CitationItem {
  source: string;
  url?: string;
  title?: string;
  lastSeen?: string;
}

interface BotSummary {
  bot: string;
  hits: number;
}

interface CompetitorSnapshot {
  name: string;
  acsScore?: number | string;
  schemaScore?: number;
  llmTxt?: boolean;
  isPrimary?: boolean;
}

interface StatusBadgeMeta {
  className: string;
  label: string;
  icon?: React.ReactNode;
}

const readinessHint = (hasLlmTxt?: unknown) => {
  if (typeof hasLlmTxt === "boolean") {
    return hasLlmTxt
      ? "LLM.txt directives detected. Review periodically to keep AI guidance fresh."
      : "No LLM.txt file found. Generate one to direct AI crawlers.";
  }
  return "LLM.txt status unavailable from the latest scan.";
};

const statusBadge = (status?: string): StatusBadgeMeta => {
  switch ((status || "").toLowerCase()) {
    case "complete":
    case "implemented":
      return {
        className: "bg-emerald-500/20 text-emerald-300 border-emerald-500/40",
        label: status ?? "Complete",
        icon: <CheckCircle className="h-4 w-4" />,
      };
    case "good":
    case "partial":
      return {
        className: "bg-blue-500/15 text-blue-300 border-blue-500/30",
        label: status ?? "Good",
        icon: <TrendingUp className="h-4 w-4" />,
      };
    case "needs work":
    case "needs-work":
      return {
        className: "bg-orange-500/15 text-orange-300 border-orange-500/30",
        label: status ?? "Needs Work",
        icon: <AlertCircle className="h-4 w-4" />,
      };
    case "missing":
      return {
        className: "bg-red-500/15 text-red-300 border-red-500/30",
        label: status ?? "Missing",
        icon: <AlertCircle className="h-4 w-4" />,
      };
    default:
      return {
        className: "bg-muted text-muted-foreground border-border/40",
        label: status ?? "Unknown",
        icon: <AlertCircle className="h-4 w-4" />,
      };
  }
};

const ACSDeepDivePage = () => {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = Number(projectId || 0);
  const projectSlug = projectId ?? (projectIdNum ? String(projectIdNum) : "");

  const acsOverview = useACSOverview(projectIdNum);
  const acsRecs = useACSRecommendations(projectIdNum);
  const queryClient = useQueryClient();
  // SSE: refresh ACS data when a scan completes
  useDashboardEvents(String(projectIdNum || ''), {
    withCredentials: true,
    onMessage: (evt) => {
      const type = String(evt.event || '').toUpperCase();
      const payload = evt.data as unknown;
      if (type === 'SCAN_COMPLETED' || type === 'scan_completed' || type === 'STAGE_CHANGED' || type === 'stage_changed') {
        const stage = (payload && typeof payload === 'object' && 'stage' in (payload as Record<string, unknown>))
          ? String((payload as { stage?: string }).stage)
          : undefined;
        if (type.toLowerCase().includes('stage') && stage !== 'completed') return;
        queryClient.invalidateQueries({ queryKey: ['dcs','acs','overview', projectIdNum] });
        queryClient.invalidateQueries({ queryKey: ['dcs','acs','recommendations', projectIdNum] });
      }
    },
  });

  const readiness = acsOverview.data?.readiness ?? {};

  const schemaBreakdown: SchemaItem[] = useMemo(() => {
    const raw = acsOverview.data?.schema_breakdown;
    if (Array.isArray(raw)) {
      return raw
        .filter((item): item is SchemaItem => !!item && typeof item === "object")
        .map((item) => ({
          type: String((item as SchemaItem).type ?? "Unknown"),
          coverage: Number((item as SchemaItem).coverage ?? 0),
          pages: typeof (item as SchemaItem).pages === "number" ? (item as SchemaItem).pages : undefined,
          status: (item as SchemaItem).status,
        }));
    }
    if (raw && typeof raw === "object") {
      return Object.entries(raw).map(([type, value]) => {
        if (value && typeof value === "object") {
          const v = value as Record<string, unknown>;
          return {
            type,
            coverage: Number(v.coverage ?? 0),
            pages: typeof v.pages === "number" ? v.pages : undefined,
            status: typeof v.status === "string" ? v.status : undefined,
          };
        }
        return {
          type,
          coverage: typeof value === "number" ? value : 0,
        };
      });
    }
    return [];
  }, [acsOverview.data?.schema_breakdown]);

  const observedCitations: CitationItem[] = useMemo(() => {
    const raw = (acsOverview.data as Record<string, unknown> | undefined)?.observed_citations;
    if (Array.isArray(raw)) {
      return raw.map((item) => {
        if (item && typeof item === "object") {
          const it = item as Record<string, unknown>;
          return {
            source: String(it.source ?? it.hostname ?? it.domain ?? "Unknown"),
            url: typeof it.url === "string" ? it.url : undefined,
            title: typeof it.title === "string" ? it.title : undefined,
            lastSeen: typeof it.last_seen === "string" ? it.last_seen : undefined,
          };
        }
        return { source: "Unknown" };
      });
    }
    return [];
  }, [acsOverview.data]);

  // Observed Citations Filters
  const [citationFilter, setCitationFilter] = useState<string>("");
  const [citationRange, setCitationRange] = useState<"all" | 7 | 30 | 90>("all");
  const filteredCitations: CitationItem[] = useMemo(() => {
    const lower = citationFilter.trim().toLowerCase();
    const cutoff = (() => {
      if (citationRange === "all") return undefined;
      const d = new Date();
      d.setDate(d.getDate() - citationRange);
      return d;
    })();
    return observedCitations
      .filter((c) =>
        lower ? (c.source?.toLowerCase().includes(lower) || (c.title ?? "").toLowerCase().includes(lower)) : true
      )
      .filter((c) => {
        if (!cutoff || !c.lastSeen) return true;
        const t = new Date(c.lastSeen);
        return t >= cutoff;
      })
      .sort((a, b) => {
        const ta = a.lastSeen ? new Date(a.lastSeen).getTime() : 0;
        const tb = b.lastSeen ? new Date(b.lastSeen).getTime() : 0;
        return tb - ta;
      });
  }, [observedCitations, citationFilter, citationRange]);

  // Build a simple 30-day citations trend series from filtered citations
  const citationTrendDays = 30;
  const citationTrendSeries: number[] = useMemo(() => {
    const counts: Record<string, number> = {};
    const today = new Date();
    for (let i = 0; i < citationTrendDays; i++) {
      const d = new Date(today);
      d.setDate(today.getDate() - (citationTrendDays - 1 - i));
      const key = d.toISOString().slice(0, 10);
      counts[key] = 0;
    }
    for (const c of filteredCitations) {
      if (!c.lastSeen) continue;
      const key = new Date(c.lastSeen).toISOString().slice(0, 10);
      if (key in counts) counts[key] += 1;
    }
    return Object.values(counts);
  }, [filteredCitations]);

  const botLogSummary: BotSummary[] = useMemo(() => {
    const raw = (acsOverview.data as Record<string, unknown> | undefined)?.bot_logs;
    if (raw && typeof raw === "object") {
      const totals = (raw as Record<string, unknown>).totals;
      if (totals && typeof totals === "object") {
        return Object.entries(totals as Record<string, number>).map(([bot, hits]) => ({
          bot,
          hits,
        }));
      }
    }
    return [];
  }, [acsOverview.data]);

  const competitorSnapshot: CompetitorSnapshot[] = useMemo(() => {
    const raw = (acsOverview.data as Record<string, unknown> | undefined)?.competitor_snapshot;
    if (Array.isArray(raw)) {
      return raw.map((item) => {
        if (item && typeof item === "object") {
          const it = item as Record<string, unknown>;
          const acsRaw = it.acs_score;
          let mappedAcs: string | number | undefined;
          if (typeof acsRaw === "number" || typeof acsRaw === "string") {
            mappedAcs = acsRaw;
          }
          return {
            name: String(it.name ?? it.domain ?? "Competitor"),
            acsScore: mappedAcs,
            schemaScore: typeof it.schema_score === "number" ? it.schema_score : undefined,
            llmTxt: Boolean(it.llm_txt ?? it.has_llm_txt),
            isPrimary: Boolean(it.is_primary ?? false),
          };
        }
        return { name: "Competitor" };
      });
    }
    return [];
  }, [acsOverview.data]);

  const aiRecommendations = acsRecs.data?.recommendations ?? [];

  const readinessCitationScore = typeof readiness.citation_score === "number"
    ? readiness.citation_score.toFixed(1)
    : (typeof readiness.citation_score === "string" ? readiness.citation_score : "—");

  const schemaCoveragePercent = typeof readiness.schema_coverage === "number"
    ? Math.round(readiness.schema_coverage * 100)
    : undefined;

  const overviewError = acsOverview.error instanceof Error ? acsOverview.error.message : undefined;
  const recsError = acsRecs.error instanceof Error ? acsRecs.error.message : undefined;

  return (
    <div className="p-6 md:p-8 space-y-8 animate-fade-in">
      {(acsOverview.isError || acsRecs.isError) && (
        <Alert variant="destructive" className="border-destructive/40">
          <AlertTitle>Unable to load all ACS data</AlertTitle>
          <AlertDescription className="space-y-1 text-sm">
            {overviewError && <div>ACS overview: {overviewError}</div>}
            {recsError && <div>AI recommendations: {recsError}</div>}
          </AlertDescription>
        </Alert>
      )}

      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <PageTitle subtitle="Comprehensive AI Citation Score analysis and optimization recommendations.">
          ACS Deep Dive
        </PageTitle>
        <div className="flex flex-col sm:flex-row items-start sm:items-center gap-3">
          <Button
            variant="default"
            size="sm"
            onClick={() => {
              // Navigate to AI Strategy Generator with ACS data pre-filled
              const schemaScore = typeof readiness.schema_coverage === "number" ? Math.round(readiness.schema_coverage * 100) : 0;
              const strategyUrl = `/${projectSlug}/ai-workspace/strategy-generator?source=acs-deep-dive&acsScore=${acsOverview.data?.acs_score ?? 0}&schemaScore=${schemaScore}&llmTxt=${readiness.llm_txt ?? false}`;
              window.location.href = strategyUrl;
            }}
            disabled={!projectSlug || acsOverview.isLoading}
            aria-label="Generate AI counter-strategy"
          >
            <Lightbulb className="h-4 w-4 mr-2" />
            Generate Counter-Strategy
          </Button>
          <div className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
            <Link
              href={projectSlug ? `/${projectSlug}/dcs-acs/llm-txt-generator` : "#"}
              className={projectSlug ? "underline" : "underline pointer-events-none opacity-50"}
            >
              Manage LLM.txt
            </Link>
            <span aria-hidden="true">•</span>
            <Link
              href={projectSlug ? `/${projectSlug}/dcs-acs/audit-dashboard` : "#"}
              className={projectSlug ? "underline" : "underline pointer-events-none opacity-50"}
            >
              View Audit Dashboard
            </Link>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="glass-card border-white/10 bg-gradient-to-br from-cyan-400/5 to-blue-500/5">
          <CardHeader className="text-center">
            <CardTitle className="flex items-center justify-center gap-2">
              <Brain className="h-6 w-6 text-cyan-400" />
              ACS Score
            </CardTitle>
          </CardHeader>
          <CardContent className="text-center space-y-4">
            {acsOverview.isLoading ? (
              <div className="flex flex-col items-center gap-2" aria-label="Loading ACS score">
                <Loader2 className="h-6 w-6 animate-spin text-muted-foreground" />
                <span className="text-xs text-muted-foreground">Fetching ACS score…</span>
              </div>
            ) : (
              <>
                <div className="text-6xl font-bold bg-gradient-to-r from-cyan-400 to-blue-500 bg-clip-text text-transparent">
                  {(typeof acsOverview.data?.acs_score === "number" ? acsOverview.data.acs_score.toFixed(1) : acsOverview.data?.acs_score) ?? "—"}
                </div>
                <Badge className="bg-emerald-500/20 text-emerald-300 border-emerald-500/40">
                  AI Readiness: {readinessCitationScore}
                </Badge>
                <p className="text-sm text-muted-foreground">
                  {(acsOverview.data?.summary as Record<string, unknown> | undefined)?.headline as string ?? "Latest AI citation health for your property"}
                </p>
              </>
            )}
          </CardContent>
        </Card>

        <Card className="glass-card border-white/10">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Shield className="h-5 w-5" />
              Schema Coverage
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-2">
            {acsOverview.isLoading ? (
              <div className="space-y-2" aria-label="Loading schema coverage">
                <div className="h-8 w-24 rounded bg-muted animate-pulse" />
                <div className="h-2 w-full rounded bg-muted animate-pulse" />
              </div>
            ) : (
              <>
                <div className="text-3xl font-bold">
                  {typeof schemaCoveragePercent === "number" ? `${schemaCoveragePercent}%` : "—"}
                </div>
                <Progress value={typeof schemaCoveragePercent === "number" ? schemaCoveragePercent : 0} className="mb-2" />
                <div className="text-sm text-muted-foreground">
                  Coverage of structured data across detected page types
                </div>
              </>
            )}
          </CardContent>
        </Card>

        <Card className="glass-card border-white/10">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5" />
              LLM.txt Status
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {acsOverview.isLoading ? (
              <div className="space-y-2" aria-label="Loading LLM.txt status">
                <div className="h-6 w-32 rounded bg-muted animate-pulse" />
                <div className="h-4 w-full rounded bg-muted animate-pulse" />
              </div>
            ) : (
              <>
                <div className="flex items-center gap-2">
                  {readiness.llm_txt ? (
                    <CheckCircle className="h-5 w-5 text-emerald-400" />
                  ) : (
                    <AlertCircle className="h-5 w-5 text-red-400" />
                  )}
                  <span className="text-lg font-semibold">{readiness.llm_txt ? "Present" : "Missing"}</span>
                </div>
                <p className="text-sm text-muted-foreground">{readinessHint(readiness.llm_txt)}</p>
                <Button asChild variant="outline" size="sm" className="w-full">
                  <Link href={projectSlug ? `/${projectSlug}/dcs-acs/llm-txt-generator` : "#"}>
                    Open LLM.txt Generator
                  </Link>
                </Button>
              </>
            )}
          </CardContent>
        </Card>
      </div>

      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Code className="h-5 w-5" />
            Schema Type Coverage
          </CardTitle>
          <CardDescription>
            Structured data implementation across detected content types
          </CardDescription>
        </CardHeader>
        <CardContent>
          {acsOverview.isLoading ? (
            <div className="space-y-3" aria-label="Loading schema breakdown">
              {Array.from({ length: 4 }).map((_, idx) => (
                <div key={idx} className="h-14 w-full rounded bg-muted/70 animate-pulse" />
              ))}
            </div>
          ) : schemaBreakdown.length > 0 ? (
            <div className="space-y-4">
              {schemaBreakdown.map((schema) => {
                const badge = statusBadge(schema.status);
                const percent = Math.max(0, Math.min(100, schema.coverage > 1 ? schema.coverage : schema.coverage * 100));

                return (
                  <div
                    key={`${schema.type}-${percent}`}
                    className="flex items-center justify-between rounded-lg bg-background/30 p-4"
                  >
                    <div className="flex flex-1 items-center gap-4">
                      <div className="min-w-0 flex-1">
                        <div className="mb-1 flex items-center gap-2">
                          <span className="truncate font-medium" title={schema.type}>
                            {schema.type}
                          </span>
                          <Badge className={badge.className}>
                            <span className="flex items-center gap-1">
                              {badge.icon}
                              {badge.label}
                            </span>
                          </Badge>
                        </div>
                        <div className="text-sm text-muted-foreground">
                          {typeof schema.pages === "number"
                            ? `${schema.pages} pages covered`
                            : "Coverage derived from sampled crawl"}
                        </div>
                      </div>
                      <div className="w-32">
                        <Progress value={percent} className="h-2" />
                        <div className="mt-1 text-xs text-muted-foreground">{percent.toFixed(0)}%</div>
                      </div>
                    </div>
                    <Button variant="ghost" size="sm" asChild>
                      <Link href={projectSlug ? `/${projectSlug}/dcs-acs/schema-manager` : "#"}>
                        <ExternalLink className="h-4 w-4" />
                      </Link>
                    </Button>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="text-sm text-muted-foreground">
              No schema breakdown detected in the latest scan.
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Zap className="h-5 w-5 text-yellow-400" />
            AI Optimization Opportunities
          </CardTitle>
          <CardDescription>
            Recommendations surfaced by the ACS pipeline and readiness rubric
          </CardDescription>
        </CardHeader>
        <CardContent>
          {acsRecs.isLoading ? (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2" aria-label="Loading AI recommendations">
              {Array.from({ length: 4 }).map((_, idx) => (
                <div key={idx} className="h-32 w-full rounded bg-muted/60 animate-pulse" />
              ))}
            </div>
          ) : aiRecommendations.length > 0 ? (
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {aiRecommendations.map((rec) => {
                const badge = statusBadge(rec.priority);
                return (
                  <Card key={rec.id} className="glass-card border-white/5">
                    <CardContent className="space-y-3 p-4">
                      <div className="flex items-start justify-between gap-2">
                        <div className="space-y-1">
                          <h3 className="font-semibold leading-tight">{rec.title}</h3>
                          {rec.description && (
                            <p className="text-sm text-muted-foreground">{rec.description}</p>
                          )}
                        </div>
                        <Badge className={badge.className}>
                          <span className="flex items-center gap-1">
                            {badge.icon}
                            {badge.label}
                          </span>
                        </Badge>
                      </div>
                      <div className="flex gap-2">
                        <Button asChild size="sm" className="flex-1">
                          <Link href={projectSlug ? `/${projectSlug}/dcs-acs/issues` : "#"}>Review issues</Link>
                        </Button>
                        <Button variant="outline" size="sm" className="flex-1" asChild>
                          <Link href={projectSlug ? `/${projectSlug}/dcs-acs/audit-dashboard` : "#"}>
                            Open dashboard
                          </Link>
                        </Button>
                      </div>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          ) : (
            <div className="text-sm text-muted-foreground">
              No AI-specific recommendations were returned for the latest scan.
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Star className="h-5 w-5 text-purple-400" />
            Competitive ACS Analysis
          </CardTitle>
          <CardDescription>
            Compare AI readiness signals against top competitors
          </CardDescription>
        </CardHeader>
        <CardContent>
          {acsOverview.isLoading ? (
            <div className="space-y-2" aria-label="Loading competitor snapshot">
              {Array.from({ length: 4 }).map((_, idx) => (
                <div key={idx} className="h-16 w-full rounded bg-muted/60 animate-pulse" />
              ))}
            </div>
          ) : competitorSnapshot.length > 0 ? (
            <div className="space-y-4">
              {competitorSnapshot.map((competitor, idx) => (
                <div
                  key={`${competitor.name}-${idx}`}
                  className="flex items-center justify-between rounded-lg bg-background/30 p-4"
                >
                  <div className="flex items-center gap-4">
                    <div className="truncate font-medium" title={competitor.name}>
                      {competitor.name}
                    </div>
                    {competitor.isPrimary && (
                      <Badge className="bg-primary/20 text-primary border-primary/40">Your Site</Badge>
                    )}
                  </div>
                  <div className="flex items-center gap-6 text-sm">
                    <div className="text-center">
                      <div className="font-semibold">
                        {typeof competitor.acsScore === "number"
                          ? competitor.acsScore.toFixed(1)
                          : competitor.acsScore ?? "—"}
                      </div>
                      <div className="text-xs text-muted-foreground">ACS Score</div>
                    </div>
                    <div className="text-center">
                      <div className="font-semibold">
                        {typeof competitor.schemaScore === "number"
                          ? `${competitor.schemaScore}%`
                          : "—"}
                      </div>
                      <div className="text-xs text-muted-foreground">Schema</div>
                    </div>
                    <div className="text-center">
                      {competitor.llmTxt ? (
                        <CheckCircle className="mx-auto h-4 w-4 text-emerald-400" />
                      ) : (
                        <AlertCircle className="mx-auto h-4 w-4 text-red-400" />
                      )}
                      <div className="text-xs text-muted-foreground">LLM.txt</div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-sm text-muted-foreground">
              No competitor benchmark data available for this scan.
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <AlertCircle className="h-5 w-5 text-cyan-300" />
            Observed AI Citations
          </CardTitle>
          <CardDescription>
            External AI answer surfaces that referenced your domain
          </CardDescription>
        </CardHeader>
        <CardContent>
          {acsOverview.isLoading ? (
            <div className="space-y-2" aria-label="Loading observed citations">
              {Array.from({ length: 4 }).map((_, idx) => (
                <div key={idx} className="h-14 w-full rounded bg-muted/70 animate-pulse" />
              ))}
            </div>
          ) : observedCitations.length > 0 ? (
            <div className="space-y-4">
              <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <input
                  type="text"
                  value={citationFilter}
                  onChange={(e) => setCitationFilter(e.target.value)}
                  placeholder="Filter by source or title"
                  className="w-full sm:w-80 rounded border bg-background/40 px-3 py-2 text-sm"
                  aria-label="Filter observed citations"
                />
                <div className="flex items-center gap-2 text-xs">
                  <button className={`px-2 py-1 rounded border ${citationRange === "all" ? "bg-primary/10 border-primary/30" : "border-border/40"}`} onClick={() => setCitationRange("all")}>All</button>
                  <button className={`px-2 py-1 rounded border ${citationRange === 7 ? "bg-primary/10 border-primary/30" : "border-border/40"}`} onClick={() => setCitationRange(7)}>7d</button>
                  <button className={`px-2 py-1 rounded border ${citationRange === 30 ? "bg-primary/10 border-primary/30" : "border-border/40"}`} onClick={() => setCitationRange(30)}>30d</button>
                  <button className={`px-2 py-1 rounded border ${citationRange === 90 ? "bg-primary/10 border-primary/30" : "border-border/40"}`} onClick={() => setCitationRange(90)}>90d</button>
                </div>
              </div>
              {/* Simple sparkline for trend (last 30 days) */}
              {citationTrendSeries.length > 0 && (
                <div className="rounded-md border border-white/10 p-3">
                  <div className="mb-2 text-xs text-muted-foreground">30-day citation trend</div>
                  <CitationsSparkline series={citationTrendSeries} height={40} />
                </div>
              )}
              {filteredCitations.map((citation, idx) => (
                <div key={`${citation.source}-${idx}`} className="space-y-2 rounded-lg bg-background/30 p-4">
                  <div className="flex items-center gap-2">
                    <Badge variant="outline">{citation.source}</Badge>
                    {citation.lastSeen && (
                      <span className="text-xs text-muted-foreground">
                        Last seen {new Date(citation.lastSeen).toLocaleDateString()}
                      </span>
                    )}
                  </div>
                  {citation.title && <div className="text-sm font-medium">{citation.title}</div>}
                  {citation.url ? (
                    <Link
                      href={citation.url}
                      target="_blank"
                      className="text-xs text-muted-foreground underline break-all"
                    >
                      {citation.url}
                    </Link>
                  ) : (
                    <div className="text-xs text-muted-foreground">No URL provided</div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div className="text-sm text-muted-foreground">
              No observed citations were returned in the latest scan.
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <TrendingUp className="h-5 w-5 text-blue-300" />
            AI Bot Activity
          </CardTitle>
          <CardDescription>
            Hits recorded from AI crawlers and discovery bots
          </CardDescription>
        </CardHeader>
        <CardContent>
          {acsOverview.isLoading ? (
            <div className="space-y-2" aria-label="Loading bot activity">
              {Array.from({ length: 3 }).map((_, idx) => (
                <div key={idx} className="h-12 w-full rounded bg-muted/70 animate-pulse" />
              ))}
            </div>
          ) : botLogSummary.length > 0 ? (
            <div className="space-y-3 text-sm">
              {/* Horizontal bar chart based on totals */}
              {(() => {
                const maxHits = Math.max(...botLogSummary.map((b) => b.hits || 0), 1);
                return (
                  <div className="space-y-2">
                    {botLogSummary.map((row) => {
                      const pct = Math.round(((row.hits || 0) / maxHits) * 100);
                      return (
                        <div key={row.bot} className="space-y-1">
                          <div className="flex items-center justify-between">
                            <span className="font-medium">{row.bot}</span>
                            <span className="text-muted-foreground">{row.hits} hits</span>
                          </div>
                          <div className="h-2 w-full rounded bg-muted/40">
                            <div
                              className="h-2 rounded bg-blue-500/60"
                              style={{ width: `${pct}%` }}
                              aria-valuenow={pct}
                              aria-valuemin={0}
                              aria-valuemax={100}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                );
              })()}
            </div>
          ) : (
            <div className="text-sm text-muted-foreground">
              No recent AI bot traffic was detected.
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default ACSDeepDivePage;

// Lightweight sparkline component (inline SVG) for citations trend
function CitationsSparkline({ series, height = 40 }: { series: number[]; height?: number }) {
  const width = Math.max(100, series.length * 4);
  const max = Math.max(...series, 1);
  const points = series
    .map((v, i) => {
      const x = (i / Math.max(series.length - 1, 1)) * width;
      const y = height - (v / max) * height;
      return `${x},${y}`;
    })
    .join(" ");
  return (
    <svg viewBox={`0 0 ${width} ${height}`} width="100%" height={height} role="img" aria-label="Citations Trend">
      <polyline fill="none" stroke="currentColor" strokeOpacity="0.8" strokeWidth="2" points={points} />
    </svg>
  );
}
