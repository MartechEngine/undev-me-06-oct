"use client";

import React from "react";
import PageTitle from "@/components/common/PageTitle";
import Link from "next/link";
import { useNumericParam, useRouteParams } from "@/lib/useRouteParams";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { useRankingHistory, useManualRankCheck } from "@/hooks/useApi";
import { useToast } from "@/components/ui/use-toast";

const RankHistoryPage = () => {
  const { projectId, keywordId } = useRouteParams<{ projectId: string; keywordId: string }>();
  const kwIdNum = useNumericParam('keywordId') || 0;
  const { data, isLoading } = useRankingHistory(kwIdNum, { days: 30, include_competitors: false });
  const manualCheck = useManualRankCheck();
  const { toast } = useToast();

  const onManualCheck = async () => {
    try {
      await manualCheck.mutateAsync(kwIdNum);
      toast({ title: "Manual check triggered", description: `Keyword #${kwIdNum}` });
    } catch (e: unknown) {
      toast({ title: "Failed to trigger check", description: e instanceof Error ? e.message : String(e), variant: "destructive" });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <PageTitle subtitle="Last 30 days trend and details">Ranking History</PageTitle>
        </div>
        <div className="flex items-center gap-2">
          <Link href={`/${projectId}/seo-toolkit/rank-tracker`} className="text-sm underline">Back to Rank Tracker</Link>
          <Button size="sm" onClick={onManualCheck} disabled={manualCheck.isPending}>{manualCheck.isPending ? "Triggering..." : "Manual Check"}</Button>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Summary</CardTitle>
          <CardDescription>Overview metrics</CardDescription>
        </CardHeader>
        <CardContent>
          {data ? (
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
              <div>
                <div className="text-xs text-muted-foreground">Total Checks</div>
                <div className="text-xl font-semibold">{data.summary.total_checks}</div>
              </div>
              <div>
                <div className="text-xs text-muted-foreground">Average Position</div>
                <div className="text-xl font-semibold">{data.summary.average_position ?? "—"}</div>
              </div>
              <div>
                <div className="text-xs text-muted-foreground">Current Position</div>
                <div className="text-xl font-semibold">{data.summary.current_position ?? "—"}</div>
              </div>
              {/* Sparkline */}
              <div className="md:col-span-3">
                <div className="text-xs text-muted-foreground mb-1">Trend (lower is better)</div>
                <Sparkline positions={(data.history || []).map(h => (
                  typeof h.position === 'number' ? h.position : null
                ))} />
              </div>
            </div>
          ) : (
            <div className="text-sm text-muted-foreground">{isLoading ? "Loading..." : "No data."}</div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Timeline</CardTitle>
          <CardDescription>Recent ranking checks</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {data?.history?.length ? (
              data.history.map((h, idx) => (
                <div key={idx} className="flex items-center justify-between p-3 rounded-lg glass-button">
                  <div className="text-sm">
                    <div className="font-medium">{new Date(h.date).toLocaleString()}</div>
                    <div className="text-xs text-muted-foreground">URL: {h.ranking_url || "—"}</div>
                  </div>
                  <div className="text-sm">
                    Pos: <strong>{h.position ?? "—"}</strong> · Δ {h.position_change ?? "—"} · Vol {h.search_volume ?? "—"}
                  </div>
                </div>
              ))
            ) : (
              <div className="text-sm text-muted-foreground">{isLoading ? "Loading..." : "No history yet."}</div>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default RankHistoryPage;

// Lightweight sparkline (no external libs)
function Sparkline({ positions }: { positions: Array<number | null> }) {
  const pts = positions.filter((p): p is number => typeof p === 'number');
  if (pts.length === 0) {
    return <div className="text-xs text-muted-foreground">No trend available</div>;
  }
  const w = 400;
  const h = 80;
  const n = pts.length;
  const min = Math.min(...pts);
  const max = Math.max(...pts);
  const pad = 6;
  const scaleX = (i: number) => pad + (i * (w - 2 * pad)) / Math.max(1, n - 1);
  // Lower positions are better; invert so better is higher on chart
  const scaleY = (v: number) => pad + ((v - min) * (h - 2 * pad)) / Math.max(1, (max - min) || 1);
  const path = pts.map((v, i) => `${i === 0 ? 'M' : 'L'} ${scaleX(i)} ${scaleY(v)}`).join(' ');
  const last = pts[pts.length - 1];
  return (
    <svg width={w} height={h} className="w-full max-w-full">
      <defs>
        <linearGradient id="spark" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0%" stopColor="rgba(59,130,246,0.6)" />
          <stop offset="100%" stopColor="rgba(59,130,246,0.1)" />
        </linearGradient>
      </defs>
      <path d={path} fill="none" stroke="url(#spark)" strokeWidth={2} />
      {/* Marker at last point */}
      <circle cx={scaleX(pts.length - 1)} cy={scaleY(last)} r={3} fill="#60a5fa" />
    </svg>
  );
}
