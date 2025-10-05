"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
// removed unused Progress import
import { Input } from "@/components/ui/input";
import {
  Target,
  TrendingUp,
  TrendingDown,
  Users,
  BarChart3,
  Search,
  Eye,
  ArrowRight,
  Loader2,
} from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { useACSOverview } from "@/hooks/useApi";
import { useRouteParams } from "@/lib/useRouteParams";
import { useDashboardEvents } from "@/lib/sse";
import { useQueryClient } from "@tanstack/react-query";

interface SnapshotCompetitor {
  name: string;
  domain?: string;
  dcs_score?: number;
  acs_score?: number | string;
  acs_grade?: string;
  estimated_traffic?: number | string;
  market_share?: number;
  strengths?: string[];
  weaknesses?: string[];
  position?: number;
  is_primary?: boolean;
  is_you?: boolean;
}

interface GapItem {
  category: string;
  your_value?: string | number;
  leader_value?: string | number;
  gap?: string;
  opportunity?: string;
  difficulty?: string;
  timeframe?: string;
}

interface KeywordOverlapItem {
  keyword: string;
  your_rank?: number;
  leader_rank?: number;
  volume?: number | string;
  difficulty?: number;
  serp_url?: string;
}

const asPercentString = (value?: number | string) => {
  if (typeof value === "number" && !Number.isNaN(value)) {
    return `${value.toFixed(1)}%`;
  }
  if (typeof value === "string" && value.trim().endsWith("%")) {
    return value.trim();
  }
  return value ? String(value) : "—";
};

const asTrafficString = (value?: number | string) => {
  if (typeof value === "number" && value >= 1000) {
    const abbreviated = value >= 1_000_000 ? `${(value / 1_000_000).toFixed(1)}M` : `${(value / 1_000).toFixed(1)}K`;
    return `${abbreviated}`;
  }
  return value ? String(value) : "—";
};

const scoreColor = (score?: number) => {
  if (typeof score !== "number" || Number.isNaN(score)) return "text-muted-foreground";
  if (score >= 90) return "text-emerald-400";
  if (score >= 80) return "text-blue-400";
  if (score >= 70) return "text-orange-400";
  return "text-red-400";
};

const gapBadgeClass = (gap?: string) => {
  if (!gap) return "bg-background/40";
  return gap.trim().startsWith("+") ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30" : "bg-red-500/15 text-red-300 border-red-500/30";
};

const difficultyBadge = (difficulty?: string) => {
  switch ((difficulty || "").toLowerCase()) {
    case "low":
      return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
    case "medium":
      return "bg-orange-500/15 text-orange-300 border-orange-500/30";
    case "high":
      return "bg-red-500/15 text-red-300 border-red-500/30";
    default:
      return "bg-muted text-muted-foreground border-border/40";
  }
};

const CompetitiveSnapshotPage = () => {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = Number(projectId || 0);
  const projectSlug = projectId ?? (projectIdNum ? String(projectIdNum) : "");
  const acsOverview = useACSOverview(projectIdNum);
  const queryClient = useQueryClient();
  // SSE: refresh ACS overview when a scan completes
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
      }
    },
  });
  const [keywordFilter, setKeywordFilter] = useState("");

  const competitorSnapshot = useMemo<SnapshotCompetitor[]>(() => {
    const raw = (acsOverview.data as Record<string, unknown> | undefined)?.competitor_snapshot;
    if (Array.isArray(raw)) {
      return raw
        .filter((item) => !!item && typeof item === "object")
        .map((item) => {
          const it = item as Record<string, unknown>;
          return {
            name: String(it.name ?? it.domain ?? "Competitor"),
            domain: typeof it.domain === "string" ? it.domain : undefined,
            dcs_score: typeof it.dcs_score === "number" ? it.dcs_score : undefined,
            acs_score: typeof it.acs_score === "number" ? it.acs_score : (typeof it.acs_grade === "string" ? it.acs_grade : undefined),
            acs_grade: typeof it.acs_grade === "string" ? it.acs_grade : undefined,
            estimated_traffic: typeof it.estimated_traffic === "number" ? it.estimated_traffic : (typeof it.estimated_traffic === "string" ? it.estimated_traffic : undefined),
            market_share: typeof it.market_share === "number" ? it.market_share : undefined,
            strengths: Array.isArray(it.strengths) ? (it.strengths as string[]) : [],
            weaknesses: Array.isArray(it.weaknesses) ? (it.weaknesses as string[]) : [],
            position: typeof it.position === "number" ? it.position : undefined,
            is_primary: Boolean(it.is_primary),
            is_you: Boolean(it.is_you),
          };
        });
    }
    return [];
  }, [acsOverview.data]);

  const gapAnalysis = useMemo<GapItem[]>(() => {
    const raw = (acsOverview.data as Record<string, unknown> | undefined)?.gap_analysis;
    if (Array.isArray(raw)) {
      return raw
        .filter((item) => !!item && typeof item === "object")
        .map((item) => {
          const it = item as Record<string, unknown>;
          return {
            category: String(it.category ?? "Gap"),
            your_value: typeof it.your_value === "number" ? it.your_value : (typeof it.your_value === "string" ? it.your_value : undefined),
            leader_value: typeof it.leader_value === "number" ? it.leader_value : (typeof it.leader_value === "string" ? it.leader_value : undefined),
            gap: typeof it.gap === "string" ? it.gap : undefined,
            opportunity: typeof it.opportunity === "string" ? it.opportunity : undefined,
            difficulty: typeof it.difficulty === "string" ? it.difficulty : undefined,
            timeframe: typeof it.timeframe === "string" ? it.timeframe : undefined,
          };
        });
    }
    return [];
  }, [acsOverview.data]);

  const keywordOverlap = useMemo<KeywordOverlapItem[]>(() => {
    const raw = (acsOverview.data as Record<string, unknown> | undefined)?.keyword_overlap;
    if (Array.isArray(raw)) {
      return raw
        .filter((item) => !!item && typeof item === "object")
        .map((item) => {
          const it = item as Record<string, unknown>;
          return {
            keyword: String(it.keyword ?? "Keyword"),
            your_rank: typeof it.your_rank === "number" ? it.your_rank : undefined,
            leader_rank: typeof it.leader_rank === "number" ? it.leader_rank : undefined,
            volume: typeof it.volume === "number" ? it.volume : (typeof it.volume === "string" ? it.volume : undefined),
            difficulty: typeof it.difficulty === "number" ? it.difficulty : undefined,
            serp_url: typeof it.serp_url === "string" ? it.serp_url : undefined,
          };
        });
    }
    return [];
  }, [acsOverview.data]);

  const filteredKeywords = useMemo(() => {
    if (!keywordFilter.trim()) return keywordOverlap;
    const needle = keywordFilter.trim().toLowerCase();
    return keywordOverlap.filter((kw) => kw.keyword.toLowerCase().includes(needle));
  }, [keywordFilter, keywordOverlap]);

  const overviewError = acsOverview.error instanceof Error ? acsOverview.error.message : undefined;

  return (
    <div className="p-6 md:p-8 space-y-8 animate-fade-in">
      {acsOverview.isError && (
        <Alert variant="destructive" className="border-destructive/40">
          <AlertTitle>Unable to load competitive snapshot</AlertTitle>
          <AlertDescription>{overviewError ?? "An unexpected error occurred while fetching ACS data."}</AlertDescription>
        </Alert>
      )}

      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <PageTitle subtitle="Competitive benchmarks to understand how your site stacks up across ACS & DCS dimensions.">
          Competitive Snapshot
        </PageTitle>
        <div className="flex items-center gap-3 text-sm text-muted-foreground">
          <Link
            href={projectSlug ? `/${projectSlug}/dcs-acs/acs-deep-dive` : "#"}
            className={projectSlug ? "underline" : "underline pointer-events-none opacity-50"}
          >
            View ACS Deep Dive
          </Link>
          <span aria-hidden="true">•</span>
          <Link
            href={projectSlug ? `/${projectSlug}/dcs-acs/audit-dashboard` : "#"}
            className={projectSlug ? "underline" : "underline pointer-events-none opacity-50"}
          >
            Audit Dashboard
          </Link>
        </div>
      </div>

      <Card className="glass-card border-white/10">
        <CardHeader className="space-y-3">
          <div className="flex items-center justify-between">
            <CardTitle className="flex items-center gap-2">
              <Target className="h-5 w-5" />
              Market Position Visualization
            </CardTitle>
            <Badge variant="outline" className="flex items-center gap-1 text-xs">
              <Users className="h-3 w-3" />
              {competitorSnapshot.length} competitors
            </Badge>
          </div>
          <CardDescription>
            Bubble plot showing ACS grade vs DCS score using the latest competitive snapshot.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="relative h-96 rounded-lg bg-gradient-to-br from-background/60 to-background/80">
            {acsOverview.isLoading ? (
              <div className="flex h-full items-center justify-center gap-2 text-sm text-muted-foreground">
                <Loader2 className="h-5 w-5 animate-spin" />
                Generating competitive visualisation…
              </div>
            ) : competitorSnapshot.length === 0 ? (
              <div className="flex h-full items-center justify-center text-sm text-muted-foreground">
                No competitor data returned for the latest scan.
              </div>
            ) : (
              <div className="absolute inset-6">
                <div className="relative h-full w-full">
                  <div className="absolute bottom-0 left-0 right-0 h-px bg-border" />
                  <div className="absolute bottom-0 left-0 top-0 w-px bg-border" />
                  <div className="absolute -bottom-6 left-1/2 -translate-x-1/2 text-xs text-muted-foreground">
                    DCS Score
                  </div>
                  <div className="absolute left-6 top-1/2 -translate-y-1/2 -rotate-90 text-xs text-muted-foreground">
                    ACS Grade
                  </div>

                  {competitorSnapshot.map((competitor, index) => {
                    const bubbleSize = competitor.is_primary || competitor.is_you ? 72 : 56;
                    const dcsScore = typeof competitor.dcs_score === "number" ? competitor.dcs_score : 70;
                    const acsNumeric = typeof competitor.acs_score === "number" ? competitor.acs_score : undefined;
                    const leftPct = Math.min(95, Math.max(5, ((dcsScore - 60) / 40) * 100));
                    const bottomPct = acsNumeric ? Math.min(90, Math.max(10, (acsNumeric / 5) * 100)) : 40 + index * 10;

                    return (
                      <div
                        key={`${competitor.name}-${index}`}
                        className="absolute -translate-x-1/2 -translate-y-1/2"
                        style={{ left: `${leftPct}%`, bottom: `${bottomPct}%` }}
                      >
                        <div
                          role="img"
                          aria-label={`${competitor.name} ${competitor.acs_score ?? competitor.acs_grade ?? "ACS"}, DCS ${competitor.dcs_score ?? "n/a"}`}
                          className={`relative flex items-center justify-center rounded-full border-2 text-xs transition-transform hover:scale-110 ${
                            competitor.is_primary || competitor.is_you
                              ? "bg-primary/20 border-primary text-primary"
                              : "bg-background/80 border-border text-muted-foreground"
                          }`}
                          style={{ width: bubbleSize, height: bubbleSize }}
                        >
                          <div className="flex flex-col items-center">
                            <span className="font-semibold text-sm">
                              {competitor.acs_score ?? competitor.acs_grade ?? "—"}
                            </span>
                            <span className="text-xs">{competitor.dcs_score ?? "—"}</span>
                          </div>
                          {(competitor.is_primary || competitor.is_you) && (
                            <span className="absolute -top-8 left-1/2 -translate-x-1/2 rounded bg-primary px-2 py-1 text-xs text-primary-foreground">
                              {competitor.is_you ? "You" : "Primary"}
                            </span>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <BarChart3 className="h-5 w-5" />
            Competitive Leaderboard
          </CardTitle>
          <CardDescription>
            Ranked performance across key ACS and DCS indicators for the latest scan.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {acsOverview.isLoading ? (
            <div className="space-y-2">
              {Array.from({ length: 4 }).map((_, idx) => (
                <div key={idx} className="h-28 w-full rounded bg-muted/60 animate-pulse" />
              ))}
            </div>
          ) : competitorSnapshot.length === 0 ? (
            <div className="text-sm text-muted-foreground">No competitors returned in the snapshot.</div>
          ) : (
            <div className="space-y-4">
              {competitorSnapshot
                .slice()
                .sort((a, b) => {
                  const positionA = a.position ?? Number.MAX_SAFE_INTEGER;
                  const positionB = b.position ?? Number.MAX_SAFE_INTEGER;
                  return positionA - positionB;
                })
                .map((competitor, index) => (
                  <Card
                    key={`${competitor.name}-${index}`}
                    className={`glass-card border-white/5 ${competitor.is_you ? "ring-2 ring-primary/40" : ""}`}
                  >
                    <CardContent className="p-4">
                      <div className="flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
                        <div className="flex items-center gap-4">
                          <Badge
                            aria-label={`Position ${competitor.position ?? index + 1}`}
                            className={competitor.is_you ? "bg-primary/20 text-primary border-primary/40" : "bg-background border-border"}
                          >
                            #{competitor.position ?? index + 1}
                          </Badge>
                          <div>
                            <div className="flex items-center gap-2 font-semibold">
                              {competitor.name}
                              {competitor.is_you && <Badge variant="secondary">You</Badge>}
                            </div>
                            {competitor.domain && (
                              <div className="text-xs text-muted-foreground">{competitor.domain}</div>
                            )}
                          </div>
                        </div>

                        <div className="grid grid-cols-2 gap-4 text-sm sm:grid-cols-4">
                          <div className="text-center">
                            <div className={`text-lg font-bold ${scoreColor(competitor.dcs_score)}`}>
                              {competitor.dcs_score ?? "—"}
                            </div>
                            <div className="text-xs text-muted-foreground">DCS Score</div>
                          </div>
                          <div className="text-center">
                            <div className="text-lg font-bold text-cyan-300">
                              {competitor.acs_score ?? competitor.acs_grade ?? "—"}
                            </div>
                            <div className="text-xs text-muted-foreground">ACS Grade</div>
                          </div>
                          <div className="text-center">
                            <div className="text-lg font-bold">{asTrafficString(competitor.estimated_traffic)}</div>
                            <div className="text-xs text-muted-foreground">Monthly Traffic</div>
                          </div>
                          <div className="text-center">
                            <div className="text-lg font-bold">{asPercentString(competitor.market_share)}</div>
                            <div className="text-xs text-muted-foreground">Market Share</div>
                          </div>
                        </div>
                      </div>

                      <div className="mt-4 grid gap-4 sm:grid-cols-2">
                        <div>
                          <div className="mb-2 flex items-center gap-2 text-sm font-medium text-emerald-300">
                            <TrendingUp className="h-4 w-4" />
                            Strengths
                          </div>
                          <div className="flex flex-wrap gap-1">
                            {(competitor.strengths ?? []).length === 0 && (
                              <span className="text-xs text-muted-foreground">Not provided.</span>
                            )}
                            {(competitor.strengths ?? []).map((strength, idxStrength) => (
                              <Badge key={idxStrength} variant="outline" className="text-xs">
                                {strength}
                              </Badge>
                            ))}
                          </div>
                        </div>
                        <div>
                          <div className="mb-2 flex items-center gap-2 text-sm font-medium text-red-300">
                            <TrendingDown className="h-4 w-4" />
                            Weaknesses
                          </div>
                          <div className="flex flex-wrap gap-1">
                            {(competitor.weaknesses ?? []).length === 0 && (
                              <span className="text-xs text-muted-foreground">Not provided.</span>
                            )}
                            {(competitor.weaknesses ?? []).map((weakness, idxWeakness) => (
                              <Badge key={idxWeakness} variant="outline" className="text-xs">
                                {weakness}
                              </Badge>
                            ))}
                          </div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <ArrowRight className="h-5 w-5" />
            Competitive Gap Analysis
          </CardTitle>
          <CardDescription>
            Opportunities surfaced by the ACS orchestrator to close the distance with market leaders.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {acsOverview.isLoading ? (
            <div className="space-y-2">
              {Array.from({ length: 4 }).map((_, idx) => (
                <div key={idx} className="h-24 w-full rounded bg-muted/60 animate-pulse" />
              ))}
            </div>
          ) : gapAnalysis.length === 0 ? (
            <div className="text-sm text-muted-foreground">No gap analysis available for the latest scan.</div>
          ) : (
            <div className="space-y-4">
              {gapAnalysis.map((gap, index) => (
                <Card key={`${gap.category}-${index}`} className="glass-card border-white/5">
                  <CardContent className="space-y-3 p-4">
                    <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                      <div>
                        <h3 className="font-semibold">{gap.category}</h3>
                        <div className="mt-1 flex flex-wrap items-center gap-3 text-sm">
                          <span>You: {gap.your_value ?? "—"}</span>
                          <ArrowRight className="h-4 w-4 text-muted-foreground" />
                          <span>Leader: {gap.leader_value ?? "—"}</span>
                          {gap.gap && (
                            <Badge className={`${gapBadgeClass(gap.gap)} border`}>{gap.gap}</Badge>
                          )}
                        </div>
                      </div>
                      <div className="flex items-center gap-2 text-xs">
                        {gap.difficulty && (
                          <Badge className={`${difficultyBadge(gap.difficulty)} border`}>
                            Difficulty: {gap.difficulty}
                          </Badge>
                        )}
                        {gap.timeframe && <Badge variant="outline">{gap.timeframe}</Badge>}
                      </div>
                    </div>
                    {gap.opportunity && (
                      <p className="text-sm text-muted-foreground">{gap.opportunity}</p>
                    )}
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="glass-card border-white/10">
        <CardHeader className="space-y-3">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <CardTitle className="flex items-center gap-2">
              <Search className="h-5 w-5" />
              Keyword Overlap Analysis
            </CardTitle>
            <div className="flex items-center gap-2">
              <Input
                value={keywordFilter}
                onChange={(event) => setKeywordFilter(event.target.value)}
                placeholder="Filter keywords…"
                className="h-9 w-48"
                aria-label="Filter overlapping keywords"
              />
              <Badge variant="outline" className="flex items-center gap-1 text-xs">
                <Search className="h-3 w-3" />
                {filteredKeywords.length} matches
              </Badge>
            </div>
          </div>
          <CardDescription>
            Keywords where you and the competitive leader are both present in SERPs.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {acsOverview.isLoading ? (
            <div className="space-y-2">
              {Array.from({ length: 5 }).map((_, idx) => (
                <div key={idx} className="h-16 w-full rounded bg-muted/60 animate-pulse" />
              ))}
            </div>
          ) : filteredKeywords.length === 0 ? (
            <div className="text-sm text-muted-foreground">
              {keywordOverlap.length === 0
                ? "No overlapping queries found in the latest scan."
                : "No keywords match your current filter."}
            </div>
          ) : (
            <div className="space-y-3">
              {filteredKeywords.map((keyword, index) => (
                <div
                  key={`${keyword.keyword}-${index}`}
                  className="flex flex-col justify-between gap-3 rounded-lg bg-background/30 p-3 sm:flex-row sm:items-center"
                >
                  <div className="flex items-center gap-4">
                    <div className="font-medium">{keyword.keyword}</div>
                    <Badge variant="outline">{keyword.volume ?? "—"}/mo</Badge>
                    {typeof keyword.difficulty === "number" && (
                      <Badge variant="outline">Diff: {keyword.difficulty}</Badge>
                    )}
                  </div>

                  <div className="flex items-center gap-6 text-sm">
                    <div className="text-center">
                      <div className="font-semibold">#{keyword.your_rank ?? "—"}</div>
                      <div className="text-xs text-muted-foreground">Your Rank</div>
                    </div>
                    <div className="text-center">
                      <div className="font-semibold">#{keyword.leader_rank ?? "—"}</div>
                      <div className="text-xs text-muted-foreground">Leader Rank</div>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      asChild
                      aria-label={`Open SERP for ${keyword.keyword}`}
                    >
                      <Link href={keyword.serp_url || `https://www.google.com/search?q=${encodeURIComponent(keyword.keyword)}`} target="_blank">
                        <Eye className="h-4 w-4" />
                      </Link>
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default CompetitiveSnapshotPage;
