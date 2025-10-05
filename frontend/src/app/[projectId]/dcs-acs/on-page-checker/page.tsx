"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { formatDistanceToNow } from "date-fns";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import {
  Search,
  Target,
  FileText,
  Code,
  Clock,
  TrendingUp,
  AlertCircle,
  CheckCircle,
  BarChart3,
  PenTool,
  Loader2,
} from "lucide-react";
import { usePrimaryDomain } from "@/hooks/useProjects";
import { useRunOnPageCheck } from "@/hooks/useApi";
import { DataReuseChips } from "@/components/common/DataReuseChips";
import type { OnPageCheckResponse, OnPageFactor, OnPageCompetitor } from "@/lib/api/dcs";

const extractScore = (value: unknown): number | null => {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim()) {
    const parsed = Number.parseFloat(value);
    if (!Number.isNaN(parsed)) return parsed;
  }
  return null;
};

const normalizePercent = (value: number | null): number => {
  if (value === null) return 0;
  const normalized = value <= 1 ? value * 100 : value;
  return Math.max(0, Math.min(100, Number.parseFloat(normalized.toFixed(1))));
};

const isNonEmptyString = (value: unknown): value is string => typeof value === "string" && value.trim().length > 0;

const formatScoreDisplay = (value: number | null, fallback?: unknown): string => {
  if (value !== null) return value % 1 === 0 ? `${value}` : value.toFixed(1);
  if (typeof fallback === "number" && Number.isFinite(fallback)) return fallback.toString();
  if (isNonEmptyString(fallback)) return fallback;
  return "—";
};

const factorStatusClass = (status?: string): string => {
  const normalized = (status || "").toLowerCase();
  switch (normalized) {
    case "good":
    case "pass":
      return "bg-emerald-500/20 text-emerald-400 border-emerald-500/50";
    case "warning":
    case "medium":
      return "bg-orange-500/20 text-orange-400 border-orange-500/50";
    case "error":
    case "fail":
    case "critical":
      return "bg-red-500/20 text-red-400 border-red-500/50";
    default:
      return "bg-slate-500/20 text-slate-300 border-slate-500/40";
  }
};

const factorStatusIcon = (status?: string) => {
  const normalized = (status || "").toLowerCase();
  if (normalized === "good" || normalized === "pass") {
    return <CheckCircle className="h-4 w-4" />;
  }
  return <AlertCircle className="h-4 w-4" />;
};

const formatDisplayValue = (value: unknown): string => {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number" && Number.isFinite(value)) return value.toLocaleString();
  if (isNonEmptyString(value)) return value;
  return "—";
};

const formatKeywordDensity = (value: unknown): string => {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number" && Number.isFinite(value)) return `${value.toFixed(2)}%`;
  if (isNonEmptyString(value)) return value;
  return "—";
};

const formatRichValue = (value: unknown): string => {
  if (isNonEmptyString(value)) return value;
  if (typeof value === "number" && Number.isFinite(value)) return value.toString();
  if (Array.isArray(value)) return value.filter(isNonEmptyString).join("\n");
  if (value && typeof value === "object") {
    const summary = (value as { summary?: unknown }).summary;
    if (isNonEmptyString(summary)) return summary;
  }
  return "—";
};

const getHttpStatus = (error: unknown): number | undefined => {
  const responseStatus = (error as { response?: { status?: number } })?.response?.status;
  if (typeof responseStatus === "number") return responseStatus;
  const directStatus = (error as { status?: number })?.status;
  return typeof directStatus === "number" ? directStatus : undefined;
};

const getErrorMessage = (error: unknown, fallback: string): string => {
  if (error instanceof Error && error.message) return error.message;
  const detail = (error as { response?: { data?: unknown } })?.response?.data;
  if (detail && typeof detail === "object") {
    const candidate =
      (detail as { detail?: unknown }).detail ??
      (detail as { message?: unknown }).message;
    if (isNonEmptyString(candidate)) return candidate;
  }
  return fallback;
};

const defaultDataReuseItems = [
  {
    id: "on-page-analysis",
    label: "On-Page Analysis",
    status: "stale" as const,
    description: "Run an analysis to populate insights",
  },
];

const OnPageChecker = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const projectIdNum = Number(projectId ?? 0);
  const primaryDomain = usePrimaryDomain(projectIdNum);

  const [url, setUrl] = useState("");
  const [keyword, setKeyword] = useState("");
  const [analysis, setAnalysis] = useState<OnPageCheckResponse | null>(null);
  const [analysisComplete, setAnalysisComplete] = useState(false);
  const [analysisError, setAnalysisError] = useState<string | null>(null);
  const [apiUnavailable, setApiUnavailable] = useState(false);

  const runOnPageCheck = useRunOnPageCheck();
  const isAnalyzing = runOnPageCheck.isPending;

  useEffect(() => {
    if (!url && primaryDomain) {
      const urlish = primaryDomain.startsWith("http") ? primaryDomain : `https://${primaryDomain}`;
      setUrl(urlish);
    }
  }, [primaryDomain, url]);

  const handleAnalyze = useCallback(async () => {
    if (!projectIdNum || !url || !keyword) return;

    setAnalysis(null);
    setAnalysisComplete(false);
    setAnalysisError(null);
    setApiUnavailable(false);

    try {
      const payload = { url: url.trim(), keyword: keyword.trim(), device: "desktop" as const };
      const data = await runOnPageCheck.mutateAsync({ projectId: projectIdNum, payload });
      setAnalysis(data);
      setAnalysisComplete(true);
    } catch (error) {
      const status = getHttpStatus(error);
      if (status === 404 || status === 501) {
        setApiUnavailable(true);
      } else {
        setAnalysisError(getErrorMessage(error, "Failed to run on-page analysis."));
      }
    }
  }, [keyword, projectIdNum, runOnPageCheck, url]);

  const handleOpenAiWriter = useCallback(() => {
    if (!url) return;
    const params = new URLSearchParams({ url, source: "on-page-checker" });
    if (keyword) params.set("keyword", keyword);
    window.open(`/${projectId}/content-toolkit/ai-writer?${params.toString()}`, "_blank", "noopener,noreferrer");
  }, [keyword, projectId, url]);

  const handleReset = useCallback(() => {
    setAnalysis(null);
    setAnalysisComplete(false);
    setAnalysisError(null);
    setApiUnavailable(false);
  }, []);

  const analysisMetrics = useMemo(() => {
    const metrics = (analysis?.metrics ?? {}) as Record<string, unknown>;
    const overallScore = extractScore(analysis?.overall_score ?? metrics.overall_score);
    const contentScore = extractScore(metrics.content_score);
    const technicalScore = extractScore(metrics.technical_score);
    const performanceScore = extractScore(metrics.performance_score ?? metrics.performance);
    const competitorAverage = extractScore(metrics.competitor_average ?? metrics.competitor_avg);
    const gradeCandidate = analysis?.grade ?? metrics.grade;
    const grade = isNonEmptyString(gradeCandidate) ? gradeCandidate : undefined;
    const competitorDelta =
      overallScore !== null && competitorAverage !== null
        ? Number.parseFloat((overallScore - competitorAverage).toFixed(1))
        : null;
    return { overallScore, contentScore, technicalScore, performanceScore, competitorAverage, competitorDelta, grade };
  }, [analysis]);

  const summary = useMemo(() => (analysis?.summary ?? {}) as Record<string, unknown>, [analysis]);

  const dataReuseItems = useMemo(() => {
    if (!analysisComplete || !analysis) return defaultDataReuseItems;
    const metadata = analysis.metadata as Record<string, unknown> | undefined;
    const refreshedRaw = metadata?.["refreshed_at"] ?? analysis.refreshed_at ?? analysis.created_at;
    const refreshedAt = typeof refreshedRaw === "string" ? refreshedRaw : undefined;
    const ttlRaw = metadata?.["ttl_minutes"];
    const ttlMinutes =
      typeof ttlRaw === "number"
        ? ttlRaw
        : typeof ttlRaw === "string"
        ? Number.parseFloat(ttlRaw)
        : undefined;
    return [
      {
        id: "on-page-analysis",
        label: "On-Page Analysis",
        status: "fresh" as const,
        ttlMinutes,
        description: refreshedAt
          ? `Last refreshed ${formatDistanceToNow(new Date(refreshedAt), { addSuffix: true })}`
          : "Latest analysis results",
      },
    ];
  }, [analysis, analysisComplete]);

  const factors = useMemo<OnPageFactor[]>(() => (Array.isArray(analysis?.factors) ? analysis.factors : []), [analysis]);
  const recommendations = useMemo<OnPageFactor[]>(() => (Array.isArray(analysis?.recommendations) ? analysis.recommendations : []), [analysis]);
  const competitors = useMemo<OnPageCompetitor[]>(() => (Array.isArray(analysis?.competitors) ? analysis.competitors : []), [analysis]);

  return (
    <div className="p-6 md:p-8 space-y-8 animate-fade-in">
      <div className="flex justify-between items-start">
        <PageTitle subtitle="Analyze and optimize your page content for target keywords against top competitors.">
          On-Page SEO Checker
        </PageTitle>
      </div>

      {apiUnavailable && (
        <Alert className="border-primary/40 bg-primary/10">
          <AlertTitle>On-Page analysis service is coming soon</AlertTitle>
          <AlertDescription>
            The backend endpoint `/api/v1/dcs-acs/projects/:id/on-page-check` is still rolling out. Configure runs today, and live
            scoring will activate automatically once the service ships.
          </AlertDescription>
        </Alert>
      )}

      {analysisError && (
        <Alert variant="destructive">
          <AlertTitle>Unable to complete analysis</AlertTitle>
          <AlertDescription>{analysisError}</AlertDescription>
        </Alert>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Search className="h-5 w-5" />
            Page Analysis Setup
          </CardTitle>
          <CardDescription>Enter the URL and target keyword to analyze on-page optimization.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="text-sm font-medium">URL to Analyze</label>
              <Input
                placeholder="https://example.com/landing-page"
                value={url}
                onChange={(event) => setUrl(event.target.value)}
              />
              <div className="text-xs text-muted-foreground">
                Need to update project domains?{" "}
                <Link href={`/${projectId}/settings/project-settings#domains`} className="underline text-primary">
                  Manage domains
                </Link>
              </div>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Target Keyword</label>
              <Input
                placeholder="digital marketing agency"
                value={keyword}
                onChange={(event) => setKeyword(event.target.value)}
              />
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="text-xs text-muted-foreground">
              Tip: Provide a keyword you actively target to benchmark against top-ranking competitors.
            </div>
            <Button onClick={handleAnalyze} disabled={!projectIdNum || !url || !keyword || isAnalyzing}>
              {isAnalyzing ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Running analysis…
                </>
              ) : (
                <>
                  <Target className="h-4 w-4 mr-2" />
                  Analyze Page
                </>
              )}
            </Button>
          </div>

          {isAnalyzing && (
            <div className="flex items-center gap-2 rounded-md border border-border/40 bg-muted/30 p-4 text-sm text-muted-foreground">
              <Loader2 className="h-4 w-4 animate-spin" />
              Running crawl, content evaluation, and competitor benchmarking. This can take up to a minute.
            </div>
          )}
        </CardContent>
      </Card>

      <div className="flex flex-wrap items-center gap-3 p-4 rounded-lg bg-muted/30 border border-border/40">
        <span className="text-sm font-medium text-muted-foreground">Analysis Data:</span>
        <DataReuseChips items={dataReuseItems} />
      </div>

      {analysisComplete && analysis && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
            <Card>
              <CardHeader className="text-center">
                <CardTitle>Overall Score</CardTitle>
              </CardHeader>
              <CardContent className="text-center space-y-2">
                <div className="text-4xl font-bold bg-gradient-to-r from-primary to-purple-400 bg-clip-text text-transparent">
                  {analysisMetrics.grade ?? "—"}
                </div>
                <div className="text-2xl font-semibold">
                  {formatScoreDisplay(analysisMetrics.overallScore, summary.overall_score)}
                </div>
                <Progress value={normalizePercent(analysisMetrics.overallScore)} />
                <div className="text-xs text-muted-foreground">
                  vs {formatScoreDisplay(analysisMetrics.competitorAverage, summary.competitor_average)} competitor avg
                  {analysisMetrics.competitorDelta !== null && (
                    <span className={`ml-1 font-medium ${analysisMetrics.competitorDelta >= 0 ? "text-emerald-400" : "text-red-400"}`}>
                      ({analysisMetrics.competitorDelta >= 0 ? "+" : ""}{analysisMetrics.competitorDelta})
                    </span>
                  )}
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="text-center">
                <CardTitle className="flex items-center justify-center gap-2">
                  <FileText className="h-5 w-5" />
                  Content
                </CardTitle>
              </CardHeader>
              <CardContent className="text-center space-y-2">
                <div className="text-3xl font-bold">{formatScoreDisplay(analysisMetrics.contentScore)}</div>
                <Progress value={normalizePercent(analysisMetrics.contentScore)} />
                <div className="text-xs text-muted-foreground">Content optimization signals</div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="text-center">
                <CardTitle className="flex items-center justify-center gap-2">
                  <Code className="h-5 w-5" />
                  Technical
                </CardTitle>
              </CardHeader>
              <CardContent className="text-center space-y-2">
                <div className="text-3xl font-bold">{formatScoreDisplay(analysisMetrics.technicalScore)}</div>
                <Progress value={normalizePercent(analysisMetrics.technicalScore)} />
                <div className="text-xs text-muted-foreground">Technical SEO compliance</div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="text-center">
                <CardTitle className="flex items-center justify-center gap-2">
                  <Clock className="h-5 w-5" />
                  Performance
                </CardTitle>
              </CardHeader>
              <CardContent className="text-center space-y-2">
                <div className="text-3xl font-bold">{formatScoreDisplay(analysisMetrics.performanceScore)}</div>
                <Progress value={normalizePercent(analysisMetrics.performanceScore)} />
                <div className="text-xs text-muted-foreground">Page experience & Core Web Vitals</div>
              </CardContent>
            </Card>
          </div>

          <div className="flex flex-wrap gap-2">
            <Button variant="outline" size="sm" onClick={handleOpenAiWriter}>
              <PenTool className="h-4 w-4 mr-2" />
              Open in AI Writer
            </Button>
            <Button variant="outline" size="sm" onClick={handleReset}>
              <Target className="h-4 w-4 mr-2" />
              New Analysis
            </Button>
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5" />
                On-Page Factors Analysis
              </CardTitle>
              <CardDescription>Detailed breakdown of key on-page elements detected during the crawl.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {factors.length === 0 && (
                <div className="rounded-md border border-border/40 bg-muted/20 p-4 text-sm text-muted-foreground">
                  No detailed factor scores were returned for this analysis.
                </div>
              )}
              {factors.map((factor, index) => (
                <Card key={`${factor.category ?? "factor"}-${index}`} className="border-border/20">
                  <CardContent className="p-4 space-y-4">
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div className="flex flex-wrap items-center gap-3">
                        <span className="font-semibold">{factor.category ?? "Unnamed factor"}</span>
                        <Badge className={factorStatusClass(factor.status)}>
                          <span className="flex items-center gap-1">
                            {factorStatusIcon(factor.status)}
                            {factor.status ?? "unknown"}
                          </span>
                        </Badge>
                        {factor.impact && <Badge variant="outline">{factor.impact} impact</Badge>}
                      </div>
                      <div className="text-right">
                        <div className="text-lg font-bold">{formatScoreDisplay(extractScore(factor.score))}</div>
                        <div className="text-xs text-muted-foreground">score</div>
                      </div>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                      <div>
                        <div className="font-medium mb-1">Current</div>
                        <div className="text-muted-foreground whitespace-pre-line">{formatRichValue(factor.current)}</div>
                      </div>
                      <div>
                        <div className="font-medium mb-1">Recommendation</div>
                        <div className="text-muted-foreground whitespace-pre-line">{formatRichValue(factor.recommendation)}</div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </CardContent>
          </Card>

          {recommendations.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <AlertCircle className="h-5 w-5" />
                  Recommended Fixes
                </CardTitle>
                <CardDescription>Prioritized actions to improve your on-page score.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {recommendations.map((item, index) => (
                  <div key={`${item.category ?? "recommendation"}-${index}`} className="rounded-md border border-border/30 bg-muted/20 p-4">
                    <div className="flex flex-wrap items-center justify-between gap-3">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge className={factorStatusClass(item.status)}>
                          <span className="flex items-center gap-1">
                            {factorStatusIcon(item.status)}
                            {item.status ?? "review"}
                          </span>
                        </Badge>
                        <span className="font-semibold">{item.category ?? "Optimization"}</span>
                      </div>
                      {item.impact && <Badge variant="outline">{item.impact} impact</Badge>}
                    </div>
                    <div className="mt-2 text-sm text-muted-foreground whitespace-pre-line">
                      {formatRichValue(item.recommendation ?? (item.details as Record<string, unknown> | undefined)?.summary)}
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          )}

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <BarChart3 className="h-5 w-5" />
                Competitor Benchmarking
              </CardTitle>
              <CardDescription>Compare your page metrics with top competitors ranking for the target keyword.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              {competitors.length === 0 && (
                <div className="rounded-md border border-border/40 bg-muted/20 p-4 text-sm text-muted-foreground">
                  No competitor data was returned. Re-run the analysis later to populate benchmarks.
                </div>
              )}
              {competitors.map((competitor, index) => {
                const position = competitor.position ?? index + 1;
                const urlValue = competitor.url ?? (competitor as { link?: string }).link;
                const titleValue = competitor.title ?? (competitor as { headline?: string }).headline ?? urlValue;
                return (
                  <Card key={`${urlValue ?? "competitor"}-${index}`} className="border-border/20">
                    <CardContent className="p-4 space-y-3">
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div className="flex items-center gap-3">
                          <Badge className="bg-primary/20 text-primary border-primary/40">#{position}</Badge>
                          <div>
                            <div className="font-semibold truncate max-w-[280px]" title={titleValue ?? undefined}>
                              {titleValue ?? "Competitor"}
                            </div>
                            <div className="text-xs text-muted-foreground truncate max-w-[280px]">{urlValue ?? "—"}</div>
                          </div>
                        </div>
                        <div className="text-sm text-muted-foreground">
                          Score: <span className="font-medium text-foreground">{formatScoreDisplay(extractScore(competitor.score))}</span>
                        </div>
                      </div>
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                        <div>
                          <div className="text-muted-foreground">Word Count</div>
                          <div className="font-medium">{formatDisplayValue(competitor.word_count ?? (competitor as { wordCount?: unknown }).wordCount)}</div>
                        </div>
                        <div>
                          <div className="text-muted-foreground">Keyword Density</div>
                          <div className="font-medium">{formatKeywordDensity(competitor.keyword_density ?? (competitor as { keywordDensity?: unknown }).keywordDensity)}</div>
                        </div>
                        <div>
                          <div className="text-muted-foreground">Load Time</div>
                          <div className="font-medium">{formatDisplayValue(competitor.load_time ?? (competitor as { loadTime?: unknown }).loadTime)}</div>
                        </div>
                        <div>
                          <div className="text-muted-foreground">Additional Notes</div>
                          <div className="font-medium text-muted-foreground line-clamp-2">
                            {formatRichValue((competitor.metadata as Record<string, unknown> | undefined)?.summary ?? (competitor.metadata as Record<string, unknown> | undefined)?.note)}
                          </div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                );
              })}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
};

export default OnPageChecker;
