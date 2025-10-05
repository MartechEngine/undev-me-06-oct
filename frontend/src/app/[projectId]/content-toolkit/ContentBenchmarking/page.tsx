"use client";

import React, { useMemo, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { 
  BarChart3, 
  Search, 
  Filter, 
  TrendingUp, 
  TrendingDown, 
  Eye,
  FileText,
  Clock,
  Target
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useRouteParams } from "@/lib/useRouteParams";
import { usePerformanceHub, useCompetitiveInsights, useContentGapAnalysis, useCompetitorContent, useSerpFeatures } from "@/hooks/useApi";

const ContentBenchmarking = () => {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = useMemo(() => Number(projectId), [projectId]);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedMetric, setSelectedMetric] = useState("overall");
  const { data: perfHub } = usePerformanceHub(projectIdNum, { time_period: "30d" });
  const { data: compInsights } = useCompetitiveInsights(projectIdNum, { time_period: "30d" });
  const { data: gapAnalysis } = useContentGapAnalysis(projectIdNum);
  const [competitorDomain, setCompetitorDomain] = useState<string>("");
  const [contentType, setContentType] = useState<string | undefined>(undefined);
  const { data: competitorData, isLoading: isCompetitorLoading, isError: isCompetitorError } = useCompetitorContent(projectIdNum, competitorDomain ? { competitor_domain: competitorDomain, content_type: contentType, limit: 20 } : undefined);
  const { data: serpData, isLoading: isSerpLoading, isError: isSerpError } = useSerpFeatures(projectIdNum);

  const benchmarkData = [
    {
      id: 1,
      url: "/blog/complete-seo-guide",
      title: "Complete SEO Guide 2024",
      yourScore: 78,
      competitorAvg: 85,
      industry: "Digital Marketing",
      wordCount: 3250,
      readability: 72,
      structure: 88,
      coverage: 75,
      freshness: 45,
      status: "needs-refresh"
    },
    {
      id: 2,
      url: "/resources/keyword-research",
      title: "Advanced Keyword Research",
      yourScore: 92,
      competitorAvg: 78,
      industry: "SaaS Tools",
      wordCount: 2890,
      readability: 85,
      structure: 95,
      coverage: 90,
      freshness: 88,
      status: "leading"
    },
    {
      id: 3,
      url: "/blog/technical-seo-audit",
      title: "Technical SEO Audit Checklist",
      yourScore: 65,
      competitorAvg: 82,
      industry: "SEO Services",
      wordCount: 1850,
      readability: 68,
      structure: 72,
      coverage: 58,
      freshness: 62,
      status: "behind"
    }
  ];

  const getStatusColor = (status: string) => {
    switch (status) {
      case "leading": return "text-emerald-400 bg-emerald-500/20 border-emerald-500/30";
      case "behind": return "text-red-400 bg-red-500/20 border-red-500/30";
      case "needs-refresh": return "text-yellow-400 bg-yellow-500/20 border-yellow-500/30";
      default: return "text-muted-foreground bg-muted/20 border-muted/30";
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "leading": return <TrendingUp size={14} />;
      case "behind": return <TrendingDown size={14} />;
      case "needs-refresh": return <Clock size={14} />;
      default: return <Eye size={14} />;
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case "leading": return "Leading";
      case "behind": return "Behind";
      case "needs-refresh": return "Needs Refresh";
      default: return "Monitoring";
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="glass-card p-6 rounded-xl">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <BarChart3 className="h-8 w-8 text-primary" />
            <div>
              <PageTitle subtitle="Compare your content performance against competitor pages on structure, coverage, and quality">
                Content Benchmarking
              </PageTitle>
            </div>
          </div>
          
          <div className="flex gap-2">
            <Button variant="outline" className="glass-button">
              <Target size={16} className="mr-2" />
              Add Competitors
            </Button>
            <Button>
              <FileText size={16} className="mr-2" />
              Generate Report
            </Button>
          </div>
        </div>
      </div>

      {/* Filters and Controls */}
      <div className="glass-card p-4 rounded-xl">
        <div className="flex flex-col lg:flex-row gap-4">
          <div className="flex-1">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search content pages..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10"
              />
            </div>
          </div>
          <div className="flex gap-2">
            <Select value={selectedMetric} onValueChange={setSelectedMetric}>
              <SelectTrigger className="w-[180px]">
                <SelectValue placeholder="Select metric" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="overall">Overall Score</SelectItem>
                <SelectItem value="structure">Structure</SelectItem>
                <SelectItem value="coverage">Coverage</SelectItem>
                <SelectItem value="readability">Readability</SelectItem>
                <SelectItem value="freshness">Freshness</SelectItem>
              </SelectContent>
            </Select>
            <Button variant="outline" size="icon">
              <Filter size={16} />
            </Button>
          </div>
        </div>
      </div>

      {/* Summary Cards (wired to Performance Hub when available) */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="glass-card">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Total Pages</p>
                <p className="text-2xl font-bold">{(perfHub as any)?.performance_metrics?.organic_traffic?.current ?? 156}</p>
              </div>
              <FileText className="h-8 w-8 text-primary opacity-50" />
            </div>
          </CardContent>
        </Card>
        <Card className="glass-card">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Leading Content</p>
                <p className="text-2xl font-bold text-emerald-400">{(compInsights as any)?.competitive_position?.overall_score ?? 42}</p>
              </div>
              <TrendingUp className="h-8 w-8 text-emerald-400 opacity-50" />
            </div>
          </CardContent>
        </Card>
        <Card className="glass-card">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Behind Competitors</p>
                <p className="text-2xl font-bold text-red-400">{(compInsights as any)?.competitive_position?.content_coverage ?? 28}</p>
              </div>
              <TrendingDown className="h-8 w-8 text-red-400 opacity-50" />
            </div>
          </CardContent>
        </Card>
        <Card className="glass-card">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Needs Refresh</p>
                <p className="text-2xl font-bold text-yellow-400">{(perfHub as any)?.performance_metrics?.dcs_score?.current ?? 34}</p>
              </div>
              <Clock className="h-8 w-8 text-yellow-400 opacity-50" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Benchmarking Results */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle>Content Benchmarking Results</CardTitle>
          <CardDescription>
            Detailed comparison of your content versus competitor averages
          </CardDescription>
        </CardHeader>
        <CardContent>
          {(compInsights as any)?.key_insights && (
            <div className="p-3 mb-4 rounded-md border border-primary/20 bg-primary/5 text-sm">
              <span className="font-medium text-primary">Key Insight:</span> {(compInsights as any).key_insights?.[0]?.description || '—'}
            </div>
          )}
          {/* Competitor selector */}
          <div className="flex flex-col sm:flex-row gap-2 items-center mb-4">
            <Input
              value={competitorDomain}
              onChange={(e) => setCompetitorDomain(e.target.value)}
              placeholder="Enter competitor domain (e.g., competitor.com)"
              className="max-w-sm"
            />
            <Select value={contentType} onValueChange={(v) => setContentType(v)}>
              <SelectTrigger className="w-[180px]">
                <SelectValue placeholder="Content type (optional)" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="blog">Blog</SelectItem>
                <SelectItem value="product">Product</SelectItem>
                <SelectItem value="landing">Landing</SelectItem>
              </SelectContent>
            </Select>
          </div>
          {/* Competitor content list */}
          <div className="space-y-3">
            {isCompetitorLoading && <div className="text-sm text-muted-foreground">Loading competitor content…</div>}
            {isCompetitorError && <div className="text-sm text-red-400">Failed to load competitor content.</div>}
            {!isCompetitorLoading && !isCompetitorError && competitorDomain && !((competitorData as any)?.content_analysis?.length) && (
              <div className="text-sm text-muted-foreground">No competitor content found for {competitorDomain}.</div>
            )}
            {((competitorData as any)?.content_analysis || []).map((row: any, idx: number) => (
              <div key={idx} className="p-3 rounded-lg border border-white/10 bg-background/30">
                <div className="flex items-center justify-between gap-4">
                  <div className="min-w-0">
                    <div className="font-medium truncate">{row.title || row.url}</div>
                    <div className="text-xs text-muted-foreground truncate">{row.url}</div>
                  </div>
                  <div className="grid grid-cols-2 lg:grid-cols-5 gap-4 text-xs">
                    <div>
                      <p className="text-muted-foreground">Type</p>
                      <p className="font-medium capitalize">{row.content_type || 'n/a'}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Words</p>
                      <p className="font-medium">{row.word_count ?? '—'}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Est. Traffic</p>
                      <p className="font-medium">{row.estimated_traffic ?? '—'}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Score</p>
                      <p className="font-medium">{row.content_score ?? '—'}</p>
                    </div>
                    <div>
                      <p className="text-muted-foreground">Updated</p>
                      <p className="font-medium">{row.last_updated ?? '—'}</p>
                    </div>
                  </div>
                </div>
              </div>
            ))}
          </div>
          {/* Content Gap Opportunities */}
          {(gapAnalysis as any)?.content_gaps && (
            <div className="mt-6">
              <h4 className="text-sm font-semibold mb-2">Content Gap Opportunities</h4>
              <div className="space-y-2">
                {((gapAnalysis as any).content_gaps as Array<any>).slice(0,5).map((g, idx) => (
                  <div key={idx} className="p-3 rounded-md border border-amber-500/20 bg-amber-500/5 text-sm flex items-center justify-between">
                    <div>
                      <div className="font-medium">{g.keyword || g.gap_type || 'Gap'}</div>
                      <div className="text-muted-foreground text-xs">Opportunity: {g.opportunity_score ?? '—'} • Action: {g.recommended_action ?? 'Improve coverage'}</div>
                    </div>
                    <Badge variant="outline" className="text-xs">{g.estimated_traffic_potential ? `${g.estimated_traffic_potential} est. visits` : 'Opportunity'}</Badge>
                  </div>
                ))}
              </div>
            </div>
          )}
          {/* SERP Features */}
          <div className="mt-6">
            <h4 className="text-sm font-semibold mb-2">SERP Features</h4>
            {isSerpLoading && <div className="text-sm text-muted-foreground">Loading SERP features…</div>}
            {isSerpError && <div className="text-sm text-red-400">Failed to load SERP features.</div>}
            {!isSerpLoading && !isSerpError && !((serpData as any)?.serp_features?.length) && (
              <div className="text-sm text-muted-foreground">No SERP features data.</div>
            )}
            <div className="space-y-2">
              {((serpData as any)?.serp_features || []).slice(0,5).map((f: any, idx: number) => (
                <div key={idx} className="p-3 rounded-md border border-blue-500/20 bg-blue-500/5 text-sm">
                  <div className="font-medium">{f.keyword}</div>
                  <div className="text-xs text-muted-foreground">Features: {(f.features_present || []).join(', ') || '—'}</div>
                  <div className="text-xs text-muted-foreground">Opportunity: {f.opportunity_score ?? '—'}</div>
                </div>
              ))}
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default ContentBenchmarking;