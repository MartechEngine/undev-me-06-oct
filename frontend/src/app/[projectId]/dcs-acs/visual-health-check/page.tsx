"use client";

import React, { useMemo, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Skeleton } from "@/components/ui/skeleton";
import { Input } from "@/components/ui/input";
import {
  AlertTriangle,
  ArrowUpRight,
  Camera,
  Download,
  Eye,
  Monitor,
  Smartphone,
} from "lucide-react";
import { useRouteParams } from "@/lib/useRouteParams";
import {
  useProjectScreenshots,
  useScreenshotSummary,
  useVisualHealthSummary,
} from "@/hooks/useApi";
import { formatDistanceToNow } from "date-fns";
import Link from "next/link";
import Image from "next/image";
import { apiClient } from "@/lib/api/core";
import { downloadScreenshot } from "./download";
import type { PageScreenshot as DcsPageScreenshot } from "@/lib/api/dcs";
import { useDashboardEvents } from "@/lib/sse";
import { useQueryClient } from "@tanstack/react-query";
import { useScanContext } from "@/app/[projectId]/dcs-acs/ScanContext";

type DeviceFilter = "desktop" | "mobile" | "unknown";

interface CWVMetric {
  key: string;
  label: string;
  value: number | string | null | undefined;
  unit?: string;
  status?: string;
}

const getStatusBadgeVariant = (status?: string | null) => {
  const normalized = (status || "").toLowerCase();
  switch (normalized) {
    case "good":
      return "bg-emerald-500/20 text-emerald-300 border-emerald-500/50";
    case "needs_improvement":
    case "needs-improvement":
      return "bg-amber-500/20 text-amber-300 border-amber-500/40";
    case "poor":
      return "bg-rose-500/20 text-rose-300 border-rose-500/50";
    default:
      return "bg-slate-500/20 text-slate-300 border-slate-500/40";
  }
};

const formatMetricValue = (value?: number | string | null, unit?: string) => {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  if (typeof value === "number") {
    if (unit === "ms") {
      return `${Math.round(value)}ms`;
    }
    if (unit === "s" && value > 0) {
      return `${(Math.round(value * 10) / 10).toFixed(1)}s`;
    }
    if (!unit && value >= 1000 && value <= 60000) {
      return `${Math.round(value)}ms`;
    }
    return `${value}`;
  }
  return String(value);
};

const extractScoreFromVitals = (metric?: number | string | null): number | null => {
  if (metric === null || metric === undefined) return null;
  const parsed = Number(metric);
  return Number.isFinite(parsed) ? parsed : null;
};

const determineDeviceType = (device?: string | null): DeviceFilter => {
  const normalized = (device || "").toLowerCase();
  if (normalized.includes("desktop")) return "desktop";
  if (normalized.includes("mobile")) return "mobile";
  return "unknown";
};

const toStatusString = (value: unknown): string | undefined =>
  typeof value === "string" ? value : undefined;

const VisualHealthCheck = () => {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = Number(projectId);
  const queryClient = useQueryClient();
  const { activeScanId } = useScanContext();
  const [deviceFilter, setDeviceFilter] = useState<DeviceFilter>("desktop");
  const [selectedPageId, setSelectedPageId] = useState<number | undefined>(undefined);
  const [pageInput, setPageInput] = useState<string>("");
  const [_showCWVOverlay, _setShowCWVOverlay] = useState(false);
  const [_showBeforeAfter, _setShowBeforeAfter] = useState(false);
  const [_sliderPosition, _setSliderPosition] = useState(50);

  const visualHealthSummary = useVisualHealthSummary(projectIdNum || 0, {
    enabled: !!projectIdNum,
    refetchIntervalMs: 60_000,
  });

  const screenshotSummary = useScreenshotSummary(projectIdNum || 0, {
    enabled: !!projectIdNum,
    refetchIntervalMs: 120_000,
  });

  const pageScreenshots = useProjectScreenshots(projectIdNum || 0, selectedPageId, {
    includeAiInsights: true,
    enabled: !!projectIdNum && !!selectedPageId,
  });

  const screenshots = useMemo(() => {
    const data = pageScreenshots.data?.screenshots || [];
    if (deviceFilter === "unknown") {
      return data;
    }
    return data.filter((item) => determineDeviceType(item.device_type) === deviceFilter);
  }, [pageScreenshots.data?.screenshots, deviceFilter]);

  type ScreenshotLike = DcsPageScreenshot & { asset_id?: number | string; screenshot_id?: number | string };
  const handleDownloadShot = async (shot: ScreenshotLike) => {
    await downloadScreenshot(apiClient, projectIdNum, shot);
  };

  // SSE: refresh visual health and screenshots when a scan completes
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
        queryClient.invalidateQueries({ queryKey: ['dcs','visual-health','summary', projectIdNum] });
        queryClient.invalidateQueries({ queryKey: ['dcs','visual-health','screenshots','summary', projectIdNum] });
        queryClient.invalidateQueries({ queryKey: ['dcs','visual-health','screenshots'] });
      }
    },
  });

  const deviceTabs: Array<{ id: DeviceFilter; label: string; icon: React.ReactNode }> = [
    {
      id: "desktop",
      label: "Desktop",
      icon: <Monitor className="h-4 w-4" />,
    },
    {
      id: "mobile",
      label: "Mobile",
      icon: <Smartphone className="h-4 w-4" />,
    },
    {
      id: "unknown",
      label: "All Devices",
      icon: <ArrowUpRight className="h-4 w-4" />,
    },
  ];

  const coreVitals = visualHealthSummary.data?.core_web_vitals;
  const cwvMetrics = useMemo<CWVMetric[]>(() => ([
    {
      key: "lcp",
      label: "Largest Contentful Paint",
      value: coreVitals?.summary?.lcp ?? coreVitals?.lcp_seconds,
      unit: coreVitals?.lcp_seconds ? "s" : undefined,
      status: toStatusString(coreVitals?.category?.lcp),
    },
    {
      key: "cls",
      label: "Cumulative Layout Shift",
      value: coreVitals?.summary?.cls ?? coreVitals?.cls_score,
      status: toStatusString(coreVitals?.category?.cls),
    },
    {
      key: "fid",
      label: "First Input Delay",
      value: coreVitals?.summary?.fid ?? coreVitals?.fid_ms,
      unit: coreVitals?.fid_ms ? "ms" : undefined,
      status: toStatusString(coreVitals?.category?.fid),
    },
    {
      key: "inp",
      label: "Interaction to Next Paint",
      value: coreVitals?.summary?.inp,
      status: toStatusString(coreVitals?.category?.inp),
    },
    {
      key: "fcp",
      label: "First Contentful Paint",
      value: coreVitals?.summary?.fcp,
      status: toStatusString(coreVitals?.category?.fcp),
    },
  ]), [coreVitals]);

  const handleLoadScreenshots = () => {
    const numeric = Number(pageInput);
    if (!Number.isFinite(numeric) || numeric <= 0) {
      return;
    }
    setSelectedPageId(numeric);
  };

  const lastUpdated = visualHealthSummary.data?.last_refreshed_at
    ? formatDistanceToNow(new Date(visualHealthSummary.data.last_refreshed_at), { addSuffix: true })
    : undefined;

  const summaryErrors = visualHealthSummary.error ? [visualHealthSummary.error] : [];
  const screenshotErrors = screenshotSummary.error ? [screenshotSummary.error] : [];
  const individualErrors = pageScreenshots.error ? [pageScreenshots.error] : [];

  const combinedErrors = [...summaryErrors, ...screenshotErrors, ...individualErrors].filter(Boolean) as Error[];

  const hasAnyScreenshots = (pageScreenshots.data?.screenshots?.length || 0) > 0;
  const isLoadingAny = visualHealthSummary.isLoading || screenshotSummary.isLoading || pageScreenshots.isLoading;

  return (
    <div className="p-6 md:p-8 space-y-8 animate-fade-in">
      <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <PageTitle subtitle="Visual evidence and Core Web Vitals across your recent scans.">
          Visual Health Check
        </PageTitle>
        <div className="flex items-center gap-3 text-sm text-muted-foreground">
          {typeof activeScanId === 'string' && activeScanId && (
            <div className="rounded-full border border-border/50 px-2 py-0.5 bg-background/60">
              Scan: <span className="font-mono">{activeScanId.slice(0, 8)}</span>
            </div>
          )}
          {lastUpdated && (
            <div>Last refreshed {lastUpdated}</div>
          )}
        </div>
      </div>

      {combinedErrors.length > 0 && (
        <Card className="border-destructive/50 bg-destructive/10">
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-destructive">
              <AlertTriangle className="h-5 w-5" />
              Some visual health data could not be loaded
            </CardTitle>
            <CardDescription>
              Not all services returned data. Try rerunning scans or refreshing later.
            </CardDescription>
          </CardHeader>
          <CardContent className="text-sm space-y-1">
            {combinedErrors.map((err, idx) => (
              <div key={idx}>{err.message}</div>
            ))}
          </CardContent>
        </Card>
      )}

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <Card className="xl:col-span-2">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              Core Web Vitals
            </CardTitle>
            <CardDescription>
              Aggregated performance signals for your project
            </CardDescription>
          </CardHeader>
          <CardContent>
            {visualHealthSummary.isLoading ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {Array.from({ length: 4 }).map((_, idx) => (
                  <Skeleton key={idx} className="h-24 rounded-xl" />
                ))}
              </div>
            ) : coreVitals ? (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {cwvMetrics.map((metric) => (
                  <Card key={metric.key}>
                    <CardContent className="p-4 space-y-4">
                      <div className="space-y-1">
                        <div className="text-xs uppercase tracking-wide text-muted-foreground">
                          {metric.key}
                        </div>
                        <div className="text-sm font-medium text-foreground/80">
                          {metric.label}
                        </div>
                      </div>
                      <div className="flex items-center justify-between">
                        <div className="text-2xl font-semibold">
                          {formatMetricValue(metric.value, metric.unit)}
                        </div>
                        <Badge className={getStatusBadgeVariant(metric.status)}>
                          {(metric.status ?? "no data").replace(/_/g, " ")}
                        </Badge>
                      </div>
                      <Progress
                        value={(() => {
                          const score = extractScoreFromVitals(metric.value);
                          if (score === null) return 0;
                          if (metric.key === "cls") {
                            return Math.min(score * 100, 100);
                          }
                          if (metric.key === "lcp" || metric.key === "fcp" || metric.key === "inp") {
                            const seconds = typeof metric.value === "number" ? metric.value : Number(metric.value);
                            if (!Number.isFinite(seconds)) return 0;
                            const clamped = 1 - Math.min(seconds / 4, 1);
                            return Math.max(clamped, 0) * 100;
                          }
                          if (metric.key === "fid") {
                            const ms = typeof metric.value === "number" ? metric.value : Number(metric.value);
                            if (!Number.isFinite(ms)) return 0;
                            const clamped = 1 - Math.min(ms / 300, 1);
                            return Math.max(clamped, 0) * 100;
                          }
                          return Math.min(Math.max(score, 0), 100);
                        })()}
                        className="h-2"
                      />
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : (
              <div className="flex flex-col items-center justify-center space-y-4 py-16 text-center text-muted-foreground">
                <Monitor className="h-10 w-10" />
                <div className="max-w-sm space-y-2">
                  <p className="text-sm font-medium">No Core Web Vitals found yet</p>
                  <p className="text-sm">
                    Run a full DCS scan to capture Core Web Vitals metrics for your project.
                  </p>
                </div>
                <Button asChild variant="secondary">
                  <Link href={`/${projectId}/dcs-acs/audit-dashboard`}>
                    Launch Audit Dashboard
                  </Link>
                </Button>
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Screenshot Overview</CardTitle>
            <CardDescription>Summary of stored visual evidence</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {screenshotSummary.isLoading ? (
              <div className="space-y-4">
                {Array.from({ length: 4 }).map((_, idx) => (
                  <Skeleton key={idx} className="h-6 rounded" />
                ))}
              </div>
            ) : screenshotSummary.data ? (
              <div className="space-y-3 text-sm">
                <div className="flex items-center justify-between">
                  <span className="text-muted-foreground">Pages captured</span>
                  <span className="font-medium">{screenshotSummary.data.total_pages}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-muted-foreground">Screenshots available</span>
                  <span className="font-medium">{screenshotSummary.data.screenshots_available}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-muted-foreground">AI insights generated</span>
                  <span className="font-medium">{screenshotSummary.data.ai_insights_generated}</span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-muted-foreground">Storage used</span>
                  <span className="font-medium">{screenshotSummary.data.storage_used}</span>
                </div>
                <div className="text-xs text-muted-foreground">
                  Updated {screenshotSummary.data.last_updated ? formatDistanceToNow(new Date(screenshotSummary.data.last_updated), { addSuffix: true }) : "recently"}
                </div>
              </div>
            ) : (
              <div className="text-sm text-muted-foreground">
                We have not captured screenshots for this project yet. Run a scan to generate visual evidence.
              </div>
            )}
            <Button asChild variant="outline" className="w-full">
              <Link href={`/${projectId}/dcs-acs/audit-dashboard`}>
                Manage scans
              </Link>
            </Button>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="flex flex-wrap items-center gap-3">
            Screenshot Gallery
          </CardTitle>
          <CardDescription>
            Browse captured evidence for key pages and devices
          </CardDescription>
          <div className="mt-4 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
            <div className="flex flex-wrap gap-2">
              {deviceTabs.map((tab) => (
                <Button
                  key={tab.id}
                  variant={deviceFilter === tab.id ? "default" : "outline"}
                  size="sm"
                  onClick={() => setDeviceFilter(tab.id)}
                  className="flex items-center gap-2"
                >
                  {tab.icon}
                  {tab.label}
                </Button>
              ))}
            </div>
            <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
              <Input
                value={pageInput}
                onChange={(event) => setPageInput(event.target.value)}
                placeholder="Enter page ID"
                className="w-full sm:w-40"
                inputMode="numeric"
                aria-label="Page ID"
              />
              <Button
                variant="outline"
                size="sm"
                onClick={handleLoadScreenshots}
                disabled={!pageInput.trim()}
              >
                Load screenshots
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          {isLoadingAny ? (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
              {Array.from({ length: 3 }).map((_, idx) => (
                <Skeleton key={idx} className="aspect-video rounded-xl" />
              ))}
            </div>
          ) : !selectedPageId ? (
            <div className="flex flex-col items-center justify-center gap-3 py-16 text-center text-muted-foreground">
              <Camera className="h-10 w-10" />
              <p className="text-sm font-medium">Enter a page ID to preview screenshots.</p>
              <p className="text-sm">
                Use the input above to load screenshots captured for a specific scanned page.
              </p>
            </div>
          ) : hasAnyScreenshots ? (
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
              {screenshots.map((shot, idx) => (
                <Card key={`${shot.timestamp}-${idx}`} className="overflow-hidden">
                  <CardContent className="p-4 space-y-3">
                    <div className="relative aspect-video rounded-lg border border-border/50 bg-muted/40">
                      {!shot.url && (
                        <div className="absolute inset-0 flex items-center justify-center">
                          <Camera className="h-10 w-10 text-muted-foreground" />
                        </div>
                      )}
                      {shot.url && (
                        <Image
                          src={shot.url}
                          alt={shot.type ? `${shot.type} screenshot` : "Screenshot"}
                          fill
                          className="object-cover"
                          unoptimized
                        />
                      )}
                      <div className="absolute top-2 right-2">
                        <Badge variant="outline" className="bg-background/80 backdrop-blur">
                          {shot.device_type || 'unknown'}
                        </Badge>
                      </div>
                      <div className="absolute bottom-2 left-2 right-2 flex items-center justify-between gap-2">
                        <span className="truncate rounded bg-background/80 px-2 py-1 text-xs backdrop-blur">
                          {shot.timestamp ? formatDistanceToNow(new Date(shot.timestamp), { addSuffix: true }) : 'recently'}
                        </span>
                        {shot.url && (
                          <Button variant="ghost" size="sm" asChild>
                            <a href={shot.url} target="_blank" rel="noopener noreferrer">
                              <Eye className="h-4 w-4" />
                            </a>
                          </Button>
                        )}
                      </div>
                    </div>
                    <div className="space-y-1 text-sm">
                      <div className="flex items-center justify-between">
                        <span className="font-medium capitalize">{shot.type || 'Screenshot'}</span>
                        {typeof shot.quality_score === 'number' && (
                          <Badge>{shot.quality_score}</Badge>
                        )}
                      </div>
                      <div className="text-xs text-muted-foreground">
                        {shot.dimensions?.width && shot.dimensions?.height
                          ? `${shot.dimensions.width} × ${shot.dimensions.height}`
                          : 'Unknown dimensions'}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        className="flex-1"
                        onClick={() => handleDownloadShot(shot)}
                        disabled={!(shot && (shot.url || (shot as ScreenshotLike)?.asset_id || (shot as ScreenshotLike)?.screenshot_id))}
                      >
                        <Download className="h-4 w-4 mr-2" />
                        Download
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <div className="flex flex-col items-center justify-center gap-3 py-16 text-center text-muted-foreground">
              <Camera className="h-10 w-10" />
              <p className="text-sm font-medium">No screenshots are available yet.</p>
              <p className="text-sm">
                Start a visual health audit to populate the gallery with fresh captures.
              </p>
              <Button asChild>
                <Link href={`/${projectId}/dcs-acs/audit-dashboard`}>
                  Launch Audit Dashboard
                </Link>
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

export default VisualHealthCheck;