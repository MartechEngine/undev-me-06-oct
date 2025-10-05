"use client";

import React, { useMemo, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { useProjectId, useRouteParams } from "@/lib/useRouteParams";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useToast } from "@/components/ui/use-toast";
import { 
  useRankTrackerStats,
  useTrackedKeywords,
  useStartTrackingKeyword,
  useUpdateTrackedKeyword,
  useManualRankCheck,
  useBulkRankCheck,
  useDeleteTrackedKeyword,
} from "@/hooks/useApi";
import Link from "next/link";
import { useDashboardEvents } from "@/lib/sse";
import { useQueryClient } from "@tanstack/react-query";

const RankTrackerPage = () => {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = useProjectId() || 0;
  const { toast } = useToast();

  const stats = useRankTrackerStats(projectIdNum || 0);
  const [filters, setFilters] = useState<{ status?: string; search_engine?: string }>({});
  const pageSize = 20;
  const [page, setPage] = useState(0);
  const tracked = useTrackedKeywords(projectIdNum || 0, { ...filters, limit: pageSize, offset: page * pageSize });
  const startTracking = useStartTrackingKeyword();
  const updateTracking = useUpdateTrackedKeyword();
  const manualCheck = useManualRankCheck();
  const bulkCheck = useBulkRankCheck();
  const deleteTracked = useDeleteTrackedKeyword();

  // SSE-driven refresh for rank tracker events
  const queryClient = useQueryClient();
  useDashboardEvents(String(projectIdNum || ''), {
    withCredentials: true,
    onMessage: (evt) => {
      const type = String(evt.event || '').toUpperCase();
      if (type === 'RANK_CHECK_COMPLETED' || type === 'RANK_CHECK_FAILED' || type === 'RANKING_UPDATED') {
        queryClient.invalidateQueries({ queryKey: ['rank-tracker', 'keywords', projectIdNum || 0] });
        queryClient.invalidateQueries({ queryKey: ['rank-tracker', 'stats', projectIdNum || 0] });
      }
    },
  });

  const total = tracked.data?.total ?? 0;
  const pageCount = Math.max(1, Math.ceil(total / pageSize));
  const canPrev = page > 0;
  const canNext = (page + 1) < pageCount;

  const [selected, setSelected] = useState<Set<number>>(new Set());
  const visibleIds = useMemo(() => new Set((tracked.data?.keywords || []).map(k => k.id)), [tracked.data]);
  const allVisibleSelected = (tracked.data?.keywords || []).length > 0 && (tracked.data?.keywords || []).every(k => selected.has(k.id));
  const toggleSelectAllVisible = () => {
    const next = new Set(selected);
    if (allVisibleSelected) {
      (tracked.data?.keywords || []).forEach(k => next.delete(k.id));
    } else {
      (tracked.data?.keywords || []).forEach(k => next.add(k.id));
    }
    setSelected(next);
  };

  const onDelete = async (keywordId: number) => {
    try {
      if (!confirm(`Delete tracked keyword #${keywordId}?`)) return;
      await deleteTracked.mutateAsync(keywordId);
      toast({ title: "Deleted", description: `Keyword #${keywordId} removed from tracking` });
    } catch (e: unknown) {
      toast({ title: "Delete failed", description: e instanceof Error ? e.message : String(e), variant: "destructive" });
    }
  };
  const toggleOne = (id: number) => {
    const next = new Set(selected);
    if (next.has(id)) next.delete(id); else next.add(id);
    setSelected(next);
  };

  // Start new tracking form state
  const [kw, setKw] = useState("");
  const [engine, setEngine] = useState<"google" | "bing" | "yahoo">("google");
  const [device, setDevice] = useState<"desktop" | "mobile" | "tablet">("desktop");
  const [frequency, setFrequency] = useState<"daily" | "weekly" | "monthly">("daily");

  const onStart = async () => {
    if (!kw.trim()) {
      toast({ title: "Enter a keyword", variant: "destructive" });
      return;
    }
    try {
      await startTracking.mutateAsync({ projectId: projectIdNum, data: { keyword: kw.trim(), search_engine: engine, device, check_frequency: frequency } });
      setKw("");
      toast({ title: "Tracking started", description: `Keyword: ${kw}` });
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : String(e);
      toast({ title: "Failed to start tracking", description: msg, variant: "destructive" });
    }
  };

  const onUpdateStatus = async (keywordId: number, status: "active" | "paused" | "stopped") => {
    try {
      await updateTracking.mutateAsync({ keywordId, data: { status } });
      toast({ title: "Updated", description: `Keyword #${keywordId} → ${status}` });
    } catch (e: unknown) {
      toast({ title: "Update failed", description: e instanceof Error ? e.message : String(e), variant: "destructive" });
    }
  };

  const onManualCheck = async (keywordId: number) => {
    try {
      await manualCheck.mutateAsync(keywordId);
      toast({ title: "Manual check triggered", description: `Keyword #${keywordId}` });
    } catch (e: unknown) {
      toast({ title: "Manual check failed", description: e instanceof Error ? e.message : String(e), variant: "destructive" });
    }
  };

  const onBulkCheck = async () => {
    const ids = Array.from(selected).filter(id => visibleIds.has(id));
    if (ids.length === 0) {
      toast({ title: "No keywords selected", variant: "destructive" });
      return;
    }
    try {
      await bulkCheck.mutateAsync(ids);
      toast({ title: "Bulk check triggered", description: `${ids.length} keyword(s)` });
      setSelected(prev => {
        const next = new Set(prev);
        ids.forEach(id => next.delete(id));
        return next;
      });
    } catch (e: unknown) {
      toast({ title: "Bulk check failed", description: e instanceof Error ? e.message : String(e), variant: "destructive" });
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <PageTitle subtitle="Track keyword positions, history, and competitors">
          Rank Tracker
        </PageTitle>
      </div>

      {/* Overview Stats */}
      <Card>
        <CardHeader>
          <CardTitle>Overview</CardTitle>
          <CardDescription>Project-wide tracking stats</CardDescription>
        </CardHeader>
        <CardContent>
          {stats.data ? (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <div>
                <div className="text-sm text-muted-foreground">Total Keywords</div>
                <div className="text-2xl font-semibold">{stats.data.total_keywords}</div>
              </div>
              <div>
                <div className="text-sm text-muted-foreground">Active</div>
                <div className="text-2xl font-semibold">{stats.data.active_keywords}</div>
              </div>
              <div>
                <div className="text-sm text-muted-foreground">Avg Position</div>
                <div className="text-2xl font-semibold">{stats.data.average_position ?? "—"}</div>
              </div>
              <div>
                <div className="text-sm text-muted-foreground">Checks</div>
                <div className="text-2xl font-semibold">{stats.data.total_checks}</div>
              </div>
            </div>
          ) : (
            <div className="text-sm text-muted-foreground">Loading stats...</div>
          )}
        </CardContent>
      </Card>

      {/* Start Tracking */}
      <Card>
        <CardHeader>
          <CardTitle>Start Tracking</CardTitle>
          <CardDescription>Begin monitoring a new keyword</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-4 md:grid-cols-5">
          <Input placeholder="Keyword" value={kw} onChange={(e) => setKw(e.target.value)} className="md:col-span-2" />
          <Select value={engine} onValueChange={(v) => setEngine(v as 'google' | 'bing' | 'yahoo')}>
            <SelectTrigger><SelectValue placeholder="Search Engine" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="google">Google</SelectItem>
              <SelectItem value="bing">Bing</SelectItem>
              <SelectItem value="yahoo">Yahoo</SelectItem>
            </SelectContent>
          </Select>
          <Select value={device} onValueChange={(v) => setDevice(v as 'desktop' | 'mobile' | 'tablet')}>
            <SelectTrigger><SelectValue placeholder="Device" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="desktop">Desktop</SelectItem>
              <SelectItem value="mobile">Mobile</SelectItem>
              <SelectItem value="tablet">Tablet</SelectItem>
            </SelectContent>
          </Select>
          <Select value={frequency} onValueChange={(v) => setFrequency(v as 'daily' | 'weekly' | 'monthly')}>
            <SelectTrigger><SelectValue placeholder="Frequency" /></SelectTrigger>
            <SelectContent>
              <SelectItem value="daily">Daily</SelectItem>
              <SelectItem value="weekly">Weekly</SelectItem>
              <SelectItem value="monthly">Monthly</SelectItem>
            </SelectContent>
          </Select>
          <Button onClick={onStart} disabled={startTracking.isPending} className="md:col-span-5">{startTracking.isPending ? "Starting..." : "Start Tracking"}</Button>
        </CardContent>
      </Card>

      {/* Filters */}
      <Card>
        <CardHeader>
          <CardTitle>Tracked Keywords</CardTitle>
          <CardDescription>Manage keywords and actions</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex gap-3 flex-wrap items-center">
            <Select value={filters.status || ""} onValueChange={(v) => setFilters((f) => ({ ...f, status: v || undefined }))}>
              <SelectTrigger className="w-40"><SelectValue placeholder="Status" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="">All</SelectItem>
                <SelectItem value="active">Active</SelectItem>
                <SelectItem value="paused">Paused</SelectItem>
                <SelectItem value="stopped">Stopped</SelectItem>
              </SelectContent>
            </Select>
            <Select value={filters.search_engine || ""} onValueChange={(v) => setFilters((f) => ({ ...f, search_engine: v || undefined }))}>
              <SelectTrigger className="w-40"><SelectValue placeholder="Search Engine" /></SelectTrigger>
              <SelectContent>
                <SelectItem value="">Any</SelectItem>
                <SelectItem value="google">Google</SelectItem>
                <SelectItem value="bing">Bing</SelectItem>
                <SelectItem value="yahoo">Yahoo</SelectItem>
              </SelectContent>
            </Select>
            <div className="flex items-center gap-2 ml-auto">
              <Button variant="outline" size="sm" onClick={toggleSelectAllVisible}>{allVisibleSelected ? "Unselect All" : "Select All"}</Button>
              <Button size="sm" onClick={onBulkCheck} disabled={bulkCheck.isPending}>{bulkCheck.isPending ? "Triggering..." : "Bulk Check Selected"}</Button>
            </div>
          </div>

          {/* List */}
          <div className="space-y-3">
            {tracked.data?.keywords?.length ? (
              tracked.data.keywords.map((k) => (
                <div key={k.id} className="flex items-center justify-between p-3 rounded-lg glass-button">
                  <div className="flex items-center gap-3">
                    <input type="checkbox" className="h-4 w-4" checked={selected.has(k.id)} onChange={() => toggleOne(k.id)} />
                    <div className="space-y-1">
                      <div className="font-medium">{k.keyword}</div>
                      <div className="text-xs text-muted-foreground">
                        Pos: {k.current_position ?? "—"} · Change: {k.position_change ?? "—"} · Last: {k.last_checked ? new Date(k.last_checked).toLocaleString() : "—"}
                      </div>
                      <div className="text-[10px] text-muted-foreground">Trend: see History → sparkline</div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant="outline">{k.status}</Badge>
                    <Link href={`/${projectId}/seo-toolkit/rank-tracker/${k.id}/history`} className="text-xs underline">History</Link>
                    <Link href={`/${projectId}/seo-toolkit/rank-tracker/${k.id}/competitors`} className="text-xs underline">Competitors</Link>
                    <Button size="sm" variant="outline" onClick={() => onManualCheck(k.id)} disabled={manualCheck.isPending && (manualCheck.variables === k.id)}>Manual Check</Button>
                    {k.status !== "paused" && k.status !== "stopped" && (
                      <Button size="sm" variant="outline" onClick={() => onUpdateStatus(k.id, "paused")}>Pause</Button>
                    )}
                    {k.status === "paused" && (
                      <Button size="sm" variant="outline" onClick={() => onUpdateStatus(k.id, "active")}>Resume</Button>
                    )}
                    {k.status !== "stopped" && (
                      <Button size="sm" variant="ghost" onClick={() => onUpdateStatus(k.id, "stopped")}>Stop</Button>
                    )}
                    <Button size="sm" variant="destructive" onClick={() => onDelete(k.id)} disabled={deleteTracked.isPending && (deleteTracked.variables === k.id)}>Delete</Button>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-sm text-muted-foreground">{tracked.isLoading ? "Loading..." : "No tracked keywords yet."}</div>
            )}
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-between pt-3">
            <div className="text-xs text-muted-foreground">Page {page + 1} / {pageCount} · Total {total}</div>
            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm" disabled={!canPrev} onClick={() => setPage(p => Math.max(0, p - 1))}>Prev</Button>
              <Button variant="outline" size="sm" disabled={!canNext} onClick={() => setPage(p => p + 1)}>Next</Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default RankTrackerPage;
