"use client";

import React, { useEffect, useMemo, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { BarChart3, RefreshCw, Merge, Trash2, ExternalLink, Search, Filter, TrendingUp, AlertTriangle } from "lucide-react";
import { useRouteParams } from "@/lib/useRouteParams";
import { useListContentAudits, useCreateContentAudit, useContentAuditResults, useContentAuditInsights } from "@/hooks/useApi";

const ContentAudit = () => {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = useMemo(() => Number(projectId), [projectId]);
  const [selectedPages, setSelectedPages] = useState<string[]>([]);
  const [searchTerm, setSearchTerm] = useState("");
  const [filterAction, setFilterAction] = useState("all");
  const { data: audits } = useListContentAudits(projectIdNum);
  const [currentAuditId, setCurrentAuditId] = useState<number | undefined>(undefined);
  const createAudit = useCreateContentAudit();
  useEffect(() => {
    if (!currentAuditId && audits && audits.length > 0) {
      setCurrentAuditId(audits[0].id);
    }
  }, [audits, currentAuditId]);
  const { data: results } = useContentAuditResults(currentAuditId, { limit: 100, offset: 0 });
  const { data: insights } = useContentAuditInsights(currentAuditId);

  const apiPages = (results || []).map((r: any) => ({
    url: r.url || r.page_url || "",
    title: r.title || r.page_title || r.url || "Untitled",
    traffic: r.gsc_clicks_30d || r.traffic || 0,
    qualityScore: r.quality_score || r.score || 0,
    action: r.suggested_action || "refresh",
    issues: (r.issues || []).slice(0, 3),
    lastUpdated: r.last_updated || r.updated_at || "",
  }));

  const summaryStats = {
    totalPages: (results || []).length,
    pagesToRefresh: (apiPages || []).filter(p => p.action === 'refresh').length,
    pagesToMerge: (apiPages || []).filter(p => p.action === 'merge').length,
    pagesToDelete: (apiPages || []).filter(p => p.action === 'delete').length,
  };

  const getActionColor = (action: string) => {
    switch (action) {
      case "refresh": return "default";
      case "merge": return "secondary";
      case "delete": return "destructive";
      default: return "outline";
    }
  };

  const getActionIcon = (action: string) => {
    switch (action) {
      case "refresh": return <RefreshCw className="h-4 w-4" />;
      case "merge": return <Merge className="h-4 w-4" />;
      case "delete": return <Trash2 className="h-4 w-4" />;
      default: return null;
    }
  };

  const filteredData = apiPages.filter(item => {
    const matchesSearch = item.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         item.url.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesFilter = filterAction === "all" || item.action === filterAction;
    return matchesSearch && matchesFilter;
  });

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div>
        <PageTitle subtitle="Analyze and optimize your existing content performance">Content Audit</PageTitle>
        <div className="mt-3 flex items-center gap-2">
          <Button
            size="sm"
            onClick={async () => {
              if (!projectIdNum) return;
              await createAudit.mutateAsync({ projectId: projectIdNum, data: {} });
            }}
            disabled={!projectIdNum || createAudit.isPending}
            aria-label="Start a new content audit"
          >
            Start New Audit
          </Button>
          <Button variant="outline" size="sm" className="glass-button" asChild aria-label="Open Reporting">
            <a href={`/${projectId}/reporting`}>Reporting</a>
          </Button>
          {audits && audits.length > 0 && (
            <span className="text-xs text-muted-foreground">Latest audit ID: {audits[0].id} • Status: {audits[0].status} • Progress: {audits[0].progress_percentage ?? 0}%</span>
          )}
        </div>
      </div>

      <Tabs defaultValue="overview" className="space-y-6" aria-label="Content audit sections">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="overview" aria-label="Overview tab">Overview</TabsTrigger>
          <TabsTrigger value="analysis" aria-label="Page analysis tab">Page Analysis</TabsTrigger>
          <TabsTrigger value="recommendations" aria-label="AI recommendations tab">AI Recommendations</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-6">
          {/* Summary Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Card className="glass-card border-white/10">
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Pages</CardTitle>
                <BarChart3 className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">{summaryStats.totalPages}</div>
                <p className="text-xs text-muted-foreground">Analyzed pages</p>
              </CardContent>
            </Card>

            <Card className="glass-card border-white/10">
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">To Refresh</CardTitle>
                <RefreshCw className="h-4 w-4 text-blue-400" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-blue-400">{summaryStats.pagesToRefresh}</div>
                <p className="text-xs text-muted-foreground">Need content updates</p>
              </CardContent>
            </Card>

            <Card className="glass-card border-white/10">
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">To Merge</CardTitle>
                <Merge className="h-4 w-4 text-orange-400" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-orange-400">{summaryStats.pagesToMerge}</div>
                <p className="text-xs text-muted-foreground">Duplicate content</p>
              </CardContent>
            </Card>

            <Card className="glass-card border-white/10">
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">To Delete</CardTitle>
                <Trash2 className="h-4 w-4 text-red-400" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold text-red-400">{summaryStats.pagesToDelete}</div>
                <p className="text-xs text-muted-foreground">Low value content</p>
              </CardContent>
            </Card>
          </div>

          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Content Performance Distribution</CardTitle>
              <CardDescription>Quality scores across your content portfolio</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-sm">Excellent (80-100)</span>
                  <div className="flex items-center gap-2">
                    <Progress value={65} className="w-32" />
                    <span className="text-sm font-medium">65%</span>
                  </div>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm">Good (60-79)</span>
                  <div className="flex items-center gap-2">
                    <Progress value={25} className="w-32" />
                    <span className="text-sm font-medium">25%</span>
                  </div>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm">Needs Work (40-59)</span>
                  <div className="flex items-center gap-2">
                    <Progress value={15} className="w-32" />
                    <span className="text-sm font-medium">15%</span>
                  </div>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm">Poor (0-39)</span>
                  <div className="flex items-center gap-2">
                    <Progress value={10} className="w-32" />
                    <span className="text-sm font-medium">10%</span>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="analysis" className="space-y-6">
          {/* Search and Filter Controls */}
          <div className="flex flex-col sm:flex-row gap-4 items-center">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input
                placeholder="Search pages by title or URL..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10"
                aria-label="Search pages"
              />
            </div>
            <div className="flex items-center gap-2">
              <Filter className="h-4 w-4 text-muted-foreground" />
              <Button
                variant={filterAction === "all" ? "default" : "outline"}
                size="sm"
                onClick={() => setFilterAction("all")}
              >
                All
              </Button>
              <Button
                variant={filterAction === "refresh" ? "default" : "outline"}
                size="sm"
                onClick={() => setFilterAction("refresh")}
              >
                Refresh
              </Button>
              <Button
                variant={filterAction === "merge" ? "default" : "outline"}
                size="sm"
                onClick={() => setFilterAction("merge")}
              >
                Merge
              </Button>
              <Button
                variant={filterAction === "delete" ? "default" : "outline"}
                size="sm"
                onClick={() => setFilterAction("delete")}
              >
                Delete
              </Button>
            </div>
          </div>

          {/* Content Analysis Table */}
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Page Analysis Results</CardTitle>
              <CardDescription>Quality scores and recommended actions for each page</CardDescription>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Page</TableHead>
                    <TableHead>GSC Traffic (30d)</TableHead>
                    <TableHead>Quality Score</TableHead>
                    <TableHead>Suggested Action</TableHead>
                    <TableHead>Issues</TableHead>
                    <TableHead>Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredData.length === 0 && (
                    <TableRow>
                      <TableCell colSpan={6} className="text-center py-6 text-sm text-muted-foreground">
                        {results ? 'No pages match your search criteria.' : 'Loading page analysis results...'}
                      </TableCell>
                    </TableRow>
                  )}
                  {filteredData.map((page) => (
                    <TableRow key={page.url}>
                      <TableCell>
                        <div>
                          <div className="font-medium">{page.title}</div>
                          <div className="text-sm text-muted-foreground">{page.url}</div>
                          <div className="text-xs text-muted-foreground mt-1">
                            Last updated: {page.lastUpdated}
                          </div>
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <TrendingUp className="h-4 w-4 text-green-400" />
                          {page.traffic.toLocaleString()}
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <div className="w-16">
                            <Progress value={page.qualityScore} />
                          </div>
                          <span className="text-sm font-medium">{page.qualityScore}</span>
                        </div>
                      </TableCell>
                      <TableCell>
                        <Badge variant={getActionColor(page.action)} className="capitalize">
                          {getActionIcon(page.action)}
                          <span className="ml-1">{page.action}</span>
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <div className="space-y-1">
                          {page.issues.map((issue: string, index: number) => (
                            <Badge key={index} variant="outline" className="text-xs">
                              <AlertTriangle className="h-3 w-3 mr-1" />
                              {issue}
                            </Badge>
                          ))}
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <Button size="sm" variant="outline" aria-label={`View page ${page.title}`}>
                            <ExternalLink className="h-4 w-4" />
                          </Button>
                          {page.action === "refresh" && (
                            <Button size="sm" variant="default" aria-label={`AI refresh for ${page.title}`}>
                              AI Refresh
                            </Button>
                          )}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="recommendations" className="space-y-6">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>AI Content Strategy Recommendations</CardTitle>
              <CardDescription>Data-driven suggestions to improve your content portfolio</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-4">
                  <h3 className="text-lg font-semibold">Priority Actions</h3>
                  <div className="space-y-3">
                    {(insights || []).slice(0, 4).map((ins: any, idx: number) => (
                      <div key={idx} className="p-4 rounded-lg border border-blue-500/20 bg-blue-500/5">
                        <div className="flex items-start gap-3">
                          <RefreshCw className="h-5 w-5 text-blue-400 mt-0.5" />
                          <div>
                            <h4 className="font-medium text-blue-400">{ins.title || ins.category || 'Recommendation'}</h4>
                            <p className="text-sm text-muted-foreground mt-1">{ins.description || ins.detail || 'Improve content freshness and structure.'}</p>
                            <Button size="sm" className="mt-2" aria-label="Start AI refresh workflow">Start AI Refresh Workflow</Button>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="space-y-4">
                  <h3 className="text-lg font-semibold">Content Opportunities</h3>
                  <div className="space-y-3">
                    <div className="p-4 rounded-lg border border-green-500/20 bg-green-500/5">
                      <div className="flex items-start gap-3">
                        <TrendingUp className="h-5 w-5 text-green-400 mt-0.5" />
                        <div>
                          <h4 className="font-medium text-green-400">Top Performing Topics</h4>
                          <p className="text-sm text-muted-foreground mt-1">Consider expanding top performing clusters with new angles and internal linking.</p>
                          <Button size="sm" variant="outline" className="mt-2" aria-label="Generate content brief">Generate Content Brief</Button>
                        </div>
                      </div>
                    </div>
                    <div className="p-4 rounded-lg border border-purple-500/20 bg-purple-500/5">
                      <div className="flex items-start gap-3">
                        <BarChart3 className="h-5 w-5 text-purple-400 mt-0.5" />
                        <div>
                          <h4 className="font-medium text-purple-400">Internal Linking Gaps</h4>
                          <p className="text-sm text-muted-foreground mt-1">A portion of pages lack strategic internal links. Auto-linking could boost authority flow.</p>
                          <Button size="sm" variant="outline" className="mt-2" aria-label="Run link analysis">Run Link Analysis</Button>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default ContentAudit;