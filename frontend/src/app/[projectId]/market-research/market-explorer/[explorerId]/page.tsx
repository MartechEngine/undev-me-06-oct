"use client";

import React from "react";
import Link from "next/link";
import { useRouteParams } from "@/lib/useRouteParams";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { useMarketAnalysisDetail, useMarketAnalysisProgress, useReanalyzeMarketAnalysis, useCompetitorMap, useMarketTrends, useMarketOpportunities } from "@/hooks/useApi";
import type { MarketAnalysisDetail as MarketAnalysisDetailType } from "@/lib/api";
import { useMarketExplorerEvents } from "@/lib/sse";
import { useToast } from "@/components/ui/use-toast";
import PageTitle from "@/components/common/PageTitle";

export default function MarketExplorerDetailPage() {
  const { projectId, explorerId } = useRouteParams<{ projectId: string; explorerId: string }>();
  const { data: detail, refetch: refetchDetail } = useMarketAnalysisDetail(explorerId);
  const { data: progress, refetch: refetchProgress } = useMarketAnalysisProgress(explorerId, { enabled: !!explorerId, refetchIntervalMs: 2500 });
  const { mutateAsync: reanalyze, isPending: reanalyzing } = useReanalyzeMarketAnalysis();
  const sse = useMarketExplorerEvents(explorerId || "", { autoConnect: !!explorerId, withCredentials: true });
  const { toast } = useToast();
  const competitorMap = useCompetitorMap(explorerId);
  const trends = useMarketTrends(explorerId);
  const opportunities = useMarketOpportunities(explorerId);

  type MarketExplorerEventData = {
    progress?: number;
    progress_percentage?: number;
    status?: string;
    current_stage?: string;
  };
  const sseData: MarketExplorerEventData | undefined = (sse.lastEvent?.data as MarketExplorerEventData | undefined);

  const d: MarketAnalysisDetailType | undefined = detail;
  type TrendItem = { trend_name?: string; name?: string; trend_type?: string; type?: string };
  type OpportunityItem = { opportunity_name?: string; name?: string; opportunity_category?: string; category?: string };
  type VisualAsset = { visual_id?: string | number; title?: string; visual_type?: string; description?: string; chart_config?: Record<string, unknown>; data_points?: Record<string, unknown> };
  type Swot = { strengths?: string[]; weaknesses?: string[]; opportunities?: string[]; threats?: string[] };

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <PageTitle subtitle={`Detailed analysis of market segment ${explorerId}`}>
            Market Analysis
          </PageTitle>
        </div>
        <div className="flex items-center gap-3">
          <button
            className="text-sm px-3 py-1 rounded-md border hover:bg-accent/30"
            onClick={async () => {
              if (!explorerId) return;
              try {
                const resp = await reanalyze({ explorerId });
                toast({ title: 'Reanalysis started', description: `Explorer ${resp.explorer_id}` });
                refetchDetail();
                refetchProgress();
              } catch (e: unknown) {
                const msg = e instanceof Error ? e.message : String(e);
                toast({ title: 'Reanalysis failed', description: msg, variant: 'destructive' });
              }
            }}
            disabled={reanalyzing}
            title="Re-run the analysis"
          >
            {reanalyzing ? 'Reanalyzing…' : 'Reanalyze'}
          </button>
          <Link href={`/${projectId}/market-research/market-explorer`} className="text-sm hover:underline">
            ← Back to Market Explorer
          </Link>
        </div>
      </div>

      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle>Overview</CardTitle>
          <CardDescription>Current status and scores</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex items-center gap-2">
            <Badge variant="secondary">{sseData?.status ?? d?.status ?? progress?.status ?? "queued"}</Badge>
            <span className="text-xs text-muted-foreground">Stage: {sseData?.current_stage ?? progress?.current_stage ?? "initializing"}</span>
            <span className={`ml-auto text-[10px] px-2 py-0.5 rounded-full ${sse.isConnected ? 'bg-emerald-500/20 text-emerald-400' : 'bg-gray-500/20 text-gray-400'}`}>
              {sse.isConnected ? 'Live' : 'Connecting'}
            </span>
          </div>
          <Progress value={(sseData?.progress_percentage ?? sseData?.progress ?? progress?.progress_percentage ?? d?.progress_percentage ?? 0)} />
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-sm">
            <div className="glass-card p-3 rounded-md">
              <div className="text-muted-foreground">Market</div>
              <div className="font-medium">{d?.market_name ?? "—"}</div>
            </div>
            <div className="glass-card p-3 rounded-md">
              <div className="text-muted-foreground">Competitors</div>
              <div className="font-medium">{d?.total_competitors ?? 0}</div>
            </div>
            <div className="glass-card p-3 rounded-md">
              <div className="text-muted-foreground">Opportunities</div>
              <div className="font-medium">{d?.total_opportunities ?? 0}</div>
            </div>
          </div>
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Competitor Map Panel */}
        <Card className="glass-card border-white/10">
          <CardHeader>
            <CardTitle>Competitor Map</CardTitle>
            <CardDescription>Landscape visualization and insights</CardDescription>
          </CardHeader>
          <CardContent>
            {competitorMap.data ? (
              <div className="space-y-2 text-sm">
                <div className="font-medium">{competitorMap.data.title || 'Competitors'}</div>
                <div className="text-xs text-muted-foreground">{(competitorMap.data.insights || []).slice(0, 3).join(' · ') || 'Insights pending'}</div>
                <div className="border rounded p-2 bg-muted/20 overflow-x-auto">
                  <pre className="text-[11px] leading-snug max-h-40 overflow-auto">{JSON.stringify(competitorMap.data.chart_config || {}, null, 2)}</pre>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                  {(competitorMap.data.competitors || []).slice(0, 6).map((c, idx) => (
                    <div key={idx} className="border rounded px-2 py-1">
                      <div className="font-medium truncate">{String((c as { company_name?: unknown }).company_name || (c as { name?: unknown }).name || `Competitor ${idx+1}`)}</div>
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <div className="text-sm text-muted-foreground">{competitorMap.isLoading ? 'Loading…' : 'No competitor data yet.'}</div>
            )}
          </CardContent>
        </Card>
        {/* Trends Panel */}
        <Card className="glass-card border-white/10">
          <CardHeader>
            <CardTitle>Trends</CardTitle>
            <CardDescription>Key market trends and visualizations</CardDescription>
          </CardHeader>
          <CardContent>
            {trends.data ? (
              <div className="space-y-2 text-sm">
                <div className="font-medium">{trends.data.title || 'Trends'}</div>
                <div className="text-xs text-muted-foreground">{(trends.data.insights || []).slice(0, 3).join(' · ') || 'Insights pending'}</div>
                <div className="border rounded p-2 bg-muted/20 overflow-x-auto">
                  <pre className="text-[11px] leading-snug max-h-40 overflow-auto">{JSON.stringify(trends.data.chart_config || {}, null, 2)}</pre>
                </div>
                <ul className="list-disc pl-5 space-y-1">
                  {(trends.data.trends || []).slice(0, 6).map((t: Record<string, unknown>, idx: number) => {
                    const name = String((t as { trend_name?: unknown; name?: unknown }).trend_name || (t as { name?: unknown }).name || `Trend ${idx+1}`);
                    const type = String((t as { trend_type?: unknown; type?: unknown }).trend_type || (t as { type?: unknown }).type || '—');
                    return (
                      <li key={idx}><span className="font-medium">{name}</span> <span className="text-muted-foreground">({type})</span></li>
                    );
                  })}
                </ul>
              </div>
            ) : (
              <div className="text-sm text-muted-foreground">{trends.isLoading ? 'Loading…' : 'No trend data yet.'}</div>
            )}
          </CardContent>
        </Card>
        {/* Opportunities Panel */}
        <Card className="glass-card border-white/10">
          <CardHeader>
            <CardTitle>Opportunities</CardTitle>
            <CardDescription>High-potential areas</CardDescription>
          </CardHeader>
          <CardContent>
            {opportunities.data ? (
              <div className="space-y-2 text-sm">
                <div className="text-xs text-muted-foreground">{(opportunities.data.insights || []).slice(0, 3).join(' · ') || 'Insights pending'}</div>
                <div className="border rounded p-2 bg-muted/20 overflow-x-auto">
                  <pre className="text-[11px] leading-snug max-h-40 overflow-auto">{JSON.stringify(opportunities.data.chart_config || {}, null, 2)}</pre>
                </div>
                <ul className="list-disc pl-5 space-y-1">
                  {(opportunities.data.opportunities || []).slice(0, 6).map((o: Record<string, unknown>, idx: number) => {
                    const name = String((o as { opportunity_name?: unknown; name?: unknown }).opportunity_name || (o as { name?: unknown }).name || `Opportunity ${idx+1}`);
                    const cat = String((o as { opportunity_category?: unknown; category?: unknown }).opportunity_category || (o as { category?: unknown }).category || '—');
                    return (
                      <li key={idx}><span className="font-medium">{name}</span> <span className="text-muted-foreground">({cat})</span></li>
                    );
                  })}
                </ul>
              </div>
            ) : (
              <div className="text-sm text-muted-foreground">{opportunities.isLoading ? 'Loading…' : 'No opportunities yet.'}</div>
            )}
          </CardContent>
        </Card>
        <Card className="glass-card border-white/10">
          <CardHeader>
            <CardTitle>Competitors</CardTitle>
            <CardDescription>Top identified competitors</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {(d?.competitors || []).slice(0, 8).map((c) => (
                <div key={c.company_name} className="flex items-center justify-between text-sm border rounded-md px-3 py-2">
                  <div className="truncate">
                    <div className="font-medium truncate">{c.company_name}</div>
                    <div className="text-xs text-muted-foreground">Tier: {c.competitor_tier}</div>
                  </div>
                  <div className="text-xs text-muted-foreground">SEO: {c.seo_strength_score ?? "—"}</div>
                </div>
              ))}
              {(!d?.competitors || d.competitors.length === 0) && (
                <p className="text-sm text-muted-foreground">No competitors found yet.</p>
              )}
            </div>
          </CardContent>
        </Card>

        <Card className="glass-card border-white/10">
          <CardHeader>
            <CardTitle>Trends</CardTitle>
            <CardDescription>Key market trends</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="list-disc pl-5 space-y-1 text-sm">
              {(d?.trends || []).slice(0, 8).map((t: Record<string, unknown>, idx: number) => {
                const trend = t as TrendItem;
                return (
                  <li key={idx} className="">
                    <span className="font-medium">{trend.trend_name || trend.name}</span>{" "}
                    <span className="text-muted-foreground">({trend.trend_type || trend.type})</span>
                  </li>
                );
              })}
              {(!d?.trends || d.trends.length === 0) && (
                <p className="text-sm text-muted-foreground">No trends yet.</p>
              )}
            </ul>
          </CardContent>
        </Card>

        <Card className="glass-card border-white/10">
          <CardHeader>
            <CardTitle>Opportunities</CardTitle>
            <CardDescription>High-potential areas</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="list-disc pl-5 space-y-1 text-sm">
              {(d?.opportunities || []).slice(0, 8).map((o: Record<string, unknown>, idx: number) => {
                const opp = o as OpportunityItem;
                return (
                  <li key={idx}>
                    <span className="font-medium">{opp.opportunity_name || opp.name}</span>{" "}
                    <span className="text-muted-foreground">({opp.opportunity_category || opp.category})</span>
                  </li>
                );
              })}
              {(!d?.opportunities || d.opportunities.length === 0) && (
                <p className="text-sm text-muted-foreground">No opportunities yet.</p>
              )}
            </ul>
          </CardContent>
        </Card>

        <Card className="glass-card border-white/10">
          <CardHeader>
            <CardTitle>SWOT</CardTitle>
            <CardDescription>Summary of strengths, weaknesses, opportunities, threats</CardDescription>
          </CardHeader>
          <CardContent>
            {d?.swot_analysis ? (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
                <div>
                  <div className="font-medium mb-1">Strengths</div>
                  <ul className="list-disc pl-5 space-y-1 text-muted-foreground">
                    {((d.swot_analysis as unknown as Swot).strengths || []).slice(0, 6).map((s: string, i: number) => (<li key={i}>{s}</li>))}
                  </ul>
                </div>
                <div>
                  <div className="font-medium mb-1">Weaknesses</div>
                  <ul className="list-disc pl-5 space-y-1 text-muted-foreground">
                    {((d.swot_analysis as unknown as Swot).weaknesses || []).slice(0, 6).map((s: string, i: number) => (<li key={i}>{s}</li>))}
                  </ul>
                </div>
                <div>
                  <div className="font-medium mb-1">Opportunities</div>
                  <ul className="list-disc pl-5 space-y-1 text-muted-foreground">
                    {((d.swot_analysis as unknown as Swot).opportunities || []).slice(0, 6).map((s: string, i: number) => (<li key={i}>{s}</li>))}
                  </ul>
                </div>
                <div>
                  <div className="font-medium mb-1">Threats</div>
                  <ul className="list-disc pl-5 space-y-1 text-muted-foreground">
                    {((d.swot_analysis as unknown as Swot).threats || []).slice(0, 6).map((s: string, i: number) => (<li key={i}>{s}</li>))}
                  </ul>
                </div>
              </div>
            ) : (
              <p className="text-sm text-muted-foreground">SWOT not available yet.</p>
            )}
          </CardContent>
        </Card>
      </div>

      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle>Visuals</CardTitle>
          <CardDescription>AI generated charts & assets</CardDescription>
        </CardHeader>
        <CardContent>
          {(d?.visual_assets || []).length > 0 ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
              {d?.visual_assets.map((vRaw: Record<string, unknown>, idx: number) => {
                const v = vRaw as VisualAsset;
                const key = String(v.visual_id ?? idx);
                const cfg = (v.chart_config ?? v.data_points ?? {}) as Record<string, unknown>;
                return (
                  <div key={key} className="border rounded-md p-3 text-sm space-y-2">
                    <div className="font-medium">{v.title || v.visual_type}</div>
                    <div className="text-xs text-muted-foreground">{v.description || 'Auto-generated visual'}</div>
                    <pre className="text-xs bg-muted/20 p-2 rounded overflow-x-auto max-h-40">{JSON.stringify(cfg, null, 2)}</pre>
                  </div>
                );
              })}
            </div>
          ) : (
            <p className="text-sm text-muted-foreground">No visuals yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
