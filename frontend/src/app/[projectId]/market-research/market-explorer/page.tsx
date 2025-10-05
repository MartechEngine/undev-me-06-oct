"use client";

import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { DollarSign, Search } from "lucide-react";
import { useCreateMarketAnalysis, useMarketAnalyses, useMarketAnalysisProgress } from "@/hooks/useApi";
import { useProjectId, useRouteParams } from "@/lib/useRouteParams";
import type { MarketSegment, MarketAnalysisSummary } from "@/lib/api";
import Link from "next/link";
import { useMarketExplorerEvents } from "@/lib/sse";
import { useToast } from "@/components/ui/use-toast";
import PageTitle from "@/components/common/PageTitle";

const MarketExplorer = () => {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = useProjectId();

  const [marketName, setMarketName] = useState("");
  const [segment, setSegment] = useState<MarketSegment>("technology");
  const [geo, setGeo] = useState("Global");
  const [currentExplorerId, setCurrentExplorerId] = useState<string | undefined>(undefined);

  const { mutateAsync: createAnalysis, isPending: isCreating } = useCreateMarketAnalysis();
  const { data: analyses, refetch: refetchAnalyses } = useMarketAnalyses(projectIdNum ? { project_id: projectIdNum } : undefined);
  const { data: progressPoll } = useMarketAnalysisProgress(currentExplorerId, { enabled: !!currentExplorerId, refetchIntervalMs: 2500 });
  const sse = useMarketExplorerEvents(currentExplorerId || '', { autoConnect: !!currentExplorerId, withCredentials: true });
  const { toast } = useToast();

  type MarketExplorerEventData = {
    progress?: number;
    progress_percentage?: number;
    status?: string;
    current_stage?: string;
  };
  const sseData: MarketExplorerEventData | undefined = (sse.lastEvent?.data as MarketExplorerEventData | undefined);

  const handleAnalyze = async () => {
    if (!projectIdNum || !marketName) return;
    try {
      const resp = await createAnalysis({ projectId: projectIdNum, data: {
        market_name: marketName,
        market_segment: segment,
        target_geography: [geo],
        analysis_depth: 'standard',
        include_competitors: true,
        include_trends: true,
        include_opportunities: true,
        include_threats: true,
        include_swot: true,
      }});
      setCurrentExplorerId(resp.explorer_id);
      toast({ title: 'Analysis started', description: `${marketName} · ${segment} · ${geo}` });
      // Refresh list shortly after
      setTimeout(() => refetchAnalyses(), 1500);
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : String(e);
      toast({ title: 'Failed to start analysis', description: msg, variant: 'destructive' });
    }
  };

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div>
        <PageTitle subtitle="Create and track AI-powered market analyses">
          AI Market Explorer
        </PageTitle>
      </div>

      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle>New Market Analysis</CardTitle>
          <CardDescription>Define the market/topic to analyze</CardDescription>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <Input placeholder="Market name (e.g., B2B SaaS)" value={marketName} onChange={(e) => setMarketName(e.target.value)} />
            <Select value={segment} onValueChange={(v) => setSegment(v as MarketSegment)}>
              <SelectTrigger className="w-full"><SelectValue placeholder="Segment" /></SelectTrigger>
              <SelectContent>
                {['technology','b2b_saas','b2c_ecommerce','fintech','healthcare','education','retail','manufacturing','consulting','other'].map(s => (
                  <SelectItem key={s} value={s}>{s}</SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Input placeholder="Geography (e.g., Global, North America)" value={geo} onChange={(e) => setGeo(e.target.value)} />
          </div>
          <div className="flex justify-end">
            <Button onClick={handleAnalyze} disabled={!marketName || !projectIdNum || isCreating}>
              <Search className="h-4 w-4 mr-2" />
              {isCreating ? 'Starting…' : 'Analyze Market'}
            </Button>
          </div>
          {currentExplorerId && (
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <div className="text-xs text-muted-foreground">
                  {(sseData?.progress ?? sseData?.progress_percentage ?? progressPoll?.progress_percentage ?? 0)}%
                </div>
                <div className={`text-[10px] px-2 py-0.5 rounded-full ${sse.isConnected ? 'bg-emerald-500/20 text-emerald-400' : 'bg-gray-500/20 text-gray-400'}`}>
                  {sse.isConnected ? 'Live' : 'Connecting'}
                </div>
              </div>
              <Progress value={
                (sseData?.progress_percentage ??
                sseData?.progress ??
                (progressPoll?.progress_percentage ?? 0)
              )} />
              <p className="text-xs text-muted-foreground text-center">
                {(sseData?.status ?? progressPoll?.status ?? 'queued')} • {(sseData?.current_stage ?? progressPoll?.current_stage ?? 'initializing')} • {(sseData?.progress_percentage ?? sseData?.progress ?? progressPoll?.progress_percentage ?? 0)}%
              </p>
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="glass-card border-white/10">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
          <div>
            <CardTitle className="text-sm font-medium">Recent Analyses</CardTitle>
            <CardDescription>Latest market analyses for this project</CardDescription>
          </div>
          <DollarSign className="h-4 w-4 text-muted-foreground" />
        </CardHeader>
        <CardContent>
          <div className="space-y-2">
            {(analyses || []).slice(0, 5).map((a: MarketAnalysisSummary) => (
              <Link key={a.explorer_id} href={`/${projectId}/market-research/market-explorer/${a.explorer_id}`} className="flex items-center justify-between text-sm border rounded-md px-3 py-2 hover:bg-accent/30">
                <div className="flex-1 truncate">
                  <div className="font-medium truncate">{a.market_name}</div>
                  <div className="text-xs text-muted-foreground">{a.status} • {a.progress_percentage}%</div>
                </div>
                <div className="w-40 ml-3"><Progress value={a.progress_percentage} /></div>
              </Link>
            ))}
            {(!analyses || analyses.length === 0) && (
              <p className="text-sm text-muted-foreground">No analyses yet. Create your first one above.</p>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default MarketExplorer;