"use client";

import React, { useCallback, useDeferredValue, useEffect, useMemo, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import {
  Globe,
  Search,
  Filter,
  Download,
  ExternalLink,
  Eye,
  CheckCircle,
  XCircle,
  AlertTriangle,
  FileText,
  Loader2,
} from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { DataReuseChips } from "@/components/common/DataReuseChips";
import { useRouteParams } from "@/lib/useRouteParams";
import { useCrawledPages } from "@/hooks/useApi";
import type { CrawledPageRecord } from "@/lib/api";
import { formatDistanceToNow } from "date-fns";

const PAGE_SIZE = 25;

type IndexabilityTag =
  | "indexable"
  | "redirect"
  | "client_error"
  | "server_error"
  | "not_found"
  | "blocked"
  | "unknown";

interface EnrichedPage {
  source: CrawledPageRecord;
  statusCode: number | null;
  indexability: IndexabilityTag;
  lastCrawledAt: string | null;
}

const deriveStatusCode = (page: CrawledPageRecord): number | null => {
  if (typeof page.status_code === "number") return page.status_code;
  if (typeof page.http_status === "number") return page.http_status;
  return null;
};

const deriveIndexability = (page: CrawledPageRecord, statusCode: number | null): IndexabilityTag => {
  if (page.robots_allowed === false) return "blocked";
  if (statusCode === null) return "unknown";
  if (statusCode >= 200 && statusCode < 300) return "indexable";
  if (statusCode >= 300 && statusCode < 400) return "redirect";
  if (statusCode === 404) return "not_found";
  if (statusCode >= 400 && statusCode < 500) return "client_error";
  if (statusCode >= 500) return "server_error";
  return "unknown";
};

const getIndexabilityLabel = (tag: IndexabilityTag): string => {
  switch (tag) {
    case "indexable":
      return "Indexable";
    case "redirect":
      return "Redirect";
    case "client_error":
      return "Client Error";
    case "server_error":
      return "Server Error";
    case "not_found":
      return "Not Found";
    case "blocked":
      return "Blocked";
    default:
      return "Unknown";
  }
};

const getStatusBadgeClass = (statusCode: number | null): string => {
  if (statusCode === null) return "bg-slate-500/20 text-slate-300 border-slate-500/40";
  if (statusCode >= 200 && statusCode < 300) return "bg-emerald-500/20 text-emerald-400 border-emerald-500/50";
  if (statusCode >= 300 && statusCode < 400) return "bg-blue-500/20 text-blue-300 border-blue-500/50";
  if (statusCode >= 400 && statusCode < 500) return "bg-orange-500/20 text-orange-300 border-orange-500/40";
  if (statusCode >= 500) return "bg-red-600/20 text-red-300 border-red-600/40";
  return "bg-slate-500/20 text-slate-300 border-slate-500/40";
};

const getIndexabilityBadgeClass = (tag: IndexabilityTag): string => {
  switch (tag) {
    case "indexable":
      return "bg-emerald-500/20 text-emerald-400 border-emerald-500/40";
    case "redirect":
      return "bg-blue-500/20 text-blue-300 border-blue-500/40";
    case "blocked":
      return "bg-amber-500/20 text-amber-300 border-amber-500/40";
    case "not_found":
      return "bg-rose-500/20 text-rose-300 border-rose-500/40";
    case "client_error":
      return "bg-orange-500/20 text-orange-300 border-orange-500/40";
    case "server_error":
      return "bg-red-600/20 text-red-300 border-red-600/40";
    default:
      return "bg-slate-500/20 text-slate-300 border-slate-500/40";
  }
};

const getIndexabilityIcon = (tag: IndexabilityTag) => {
  if (tag === "indexable") return <CheckCircle className="h-4 w-4" />;
  if (tag === "not_found" || tag === "server_error" || tag === "client_error") return <XCircle className="h-4 w-4" />;
  if (tag === "blocked") return <AlertTriangle className="h-4 w-4" />;
  return <AlertTriangle className="h-4 w-4" />;
};

const matchesStatusFilter = (statusCode: number | null, filter: string): boolean => {
  if (filter === "all") return true;
  if (statusCode === null) return false;
  if (/^\d{3}$/.test(filter)) {
    return statusCode === Number(filter);
  }
  switch (filter) {
    case "2xx":
      return statusCode >= 200 && statusCode < 300;
    case "3xx":
      return statusCode >= 300 && statusCode < 400;
    case "4xx":
      return statusCode >= 400 && statusCode < 500;
    case "5xx":
      return statusCode >= 500;
    default:
      return true;
  }
};

const matchesIndexabilityFilter = (tag: IndexabilityTag, filter: string): boolean => {
  if (filter === "all") return true;
  if (filter === tag) return true;
  if (filter === "error") {
    return tag === "client_error" || tag === "server_error" || tag === "not_found";
  }
  return false;
};

const formatNumber = (value?: number | null): string => {
  if (typeof value !== "number" || Number.isNaN(value)) return "N/A";
  return value.toLocaleString();
};

const formatDateTime = (value?: string | null): string => {
  if (!value) return "Unknown";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Unknown";
  return date.toLocaleString();
};

const CrawledPages = () => {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = Number(projectId ?? 0);

  const [searchQuery, setSearchQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [indexabilityFilter, setIndexabilityFilter] = useState("all");
  const [currentPage, setCurrentPage] = useState(0);
  const [selectedPage, setSelectedPage] = useState<EnrichedPage | null>(null);
  const [showDetailDrawer, setShowDetailDrawer] = useState(false);

  const deferredSearch = useDeferredValue(searchQuery.trim());
  const offset = currentPage * PAGE_SIZE;

  const statusCodeParam = useMemo(() => {
    if (/^\d{3}$/.test(statusFilter)) {
      return Number(statusFilter);
    }
    return undefined;
  }, [statusFilter]);

  const queryParams = useMemo(() => ({
    limit: PAGE_SIZE,
    offset,
    ...(deferredSearch ? { search: deferredSearch } : {}),
    ...(statusCodeParam !== undefined ? { status_code: statusCodeParam } : {}),
  }), [offset, deferredSearch, statusCodeParam]);

  const {
    data,
    isLoading,
    isFetching,
    isError,
    error,
  } = useCrawledPages(projectIdNum, queryParams, { enabled: !!projectIdNum });

  const pages = useMemo(() => data?.pages ?? [], [data]);

  const enrichedPages = useMemo<EnrichedPage[]>(() => {
    return pages.map((page) => {
      const statusCode = deriveStatusCode(page);
      return {
        source: page,
        statusCode,
        indexability: deriveIndexability(page, statusCode),
        lastCrawledAt: page.crawled_at ?? page.last_crawled_at ?? null,
      };
    });
  }, [pages]);

  const filteredPages = useMemo(() => {
    return enrichedPages.filter(({ statusCode, indexability }) => {
      return matchesStatusFilter(statusCode, statusFilter) && matchesIndexabilityFilter(indexability, indexabilityFilter);
    });
  }, [enrichedPages, statusFilter, indexabilityFilter]);

  useEffect(() => {
    setCurrentPage(0);
  }, [deferredSearch, statusFilter, indexabilityFilter]);

  useEffect(() => {
    if (!showDetailDrawer || !selectedPage) return;
    const updated = enrichedPages.find((item) => item.source.id === selectedPage.source.id);
    if (updated) {
      setSelectedPage(updated);
    } else {
      setShowDetailDrawer(false);
    }
  }, [enrichedPages, selectedPage, showDetailDrawer]);

  const totalPages = data?.total ?? 0;
  const totalPageCount = Math.max(1, Math.ceil(totalPages / PAGE_SIZE));

  const mostRecentCrawl = useMemo(() => {
    const recent = enrichedPages
      .map((item) => item.lastCrawledAt)
      .filter((value): value is string => Boolean(value))
      .sort((a, b) => new Date(b).getTime() - new Date(a).getTime())[0];
    return recent ?? null;
  }, [enrichedPages]);

  const stats = useMemo(() => {
    const sampleIndexable = enrichedPages.filter((item) => item.indexability === "indexable").length;
    const sampleErrors = enrichedPages.filter((item) => item.indexability === "client_error" || item.indexability === "server_error" || item.indexability === "not_found").length;
    const sampleRedirects = enrichedPages.filter((item) => item.indexability === "redirect").length;
    const sampleBlocked = enrichedPages.filter((item) => item.indexability === "blocked").length;
    return [
      { label: "Total Pages", value: formatNumber(totalPages), className: "bg-blue-500/15" },
      { label: "Indexable (page)", value: formatNumber(sampleIndexable), className: "bg-emerald-500/15" },
      { label: "Redirects (page)", value: formatNumber(sampleRedirects), className: "bg-blue-400/15" },
      { label: "Errors (page)", value: formatNumber(sampleErrors), className: "bg-rose-500/15" },
      { label: "Blocked (page)", value: formatNumber(sampleBlocked), className: "bg-amber-500/15" },
    ];
  }, [enrichedPages, totalPages]);

  const handleOpenDetail = useCallback((page: EnrichedPage) => {
    setSelectedPage(page);
    setShowDetailDrawer(true);
  }, []);

  const handlePrev = useCallback(() => {
    setCurrentPage((prev) => Math.max(0, prev - 1));
  }, []);

  const handleNext = useCallback(() => {
    setCurrentPage((prev) => {
      if (prev + 1 >= totalPageCount) return prev;
      return prev + 1;
    });
  }, [totalPageCount]);

  const visiblePages = filteredPages;

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div className="flex justify-between items-start">
        <PageTitle subtitle="Comprehensive overview of all pages discovered during site crawl analysis.">
          Crawled Pages
        </PageTitle>
      </div>

      {isError && (
        <Alert variant="destructive" className="border-destructive/40">
          <AlertTitle>Unable to load crawled pages</AlertTitle>
          <AlertDescription>{error instanceof Error ? error.message : "An unexpected error occurred."}</AlertDescription>
        </Alert>
      )}

      <div className="flex flex-wrap items-center gap-3 p-4 rounded-lg bg-muted/30 border border-border/40">
        <span className="text-sm font-medium text-muted-foreground">Crawl Data:</span>
        <DataReuseChips
          items={[{
            id: "crawl-data",
            label: "Crawl Results",
            status: mostRecentCrawl ? "fresh" : "stale",
            ttlMinutes: 180,
            description: mostRecentCrawl ? `Last crawled ${formatDistanceToNow(new Date(mostRecentCrawl), { addSuffix: true })}` : "No crawl records yet",
          }]}
        />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
        {stats.map((stat) => (
          <Card key={stat.label} className={`glass-card border-white/10 ${stat.className}`}>
            <CardContent className="p-4 space-y-1">
              <div className="text-sm text-muted-foreground">{stat.label}</div>
              <div className="text-2xl font-semibold">{stat.value}</div>
            </CardContent>
          </Card>
        ))}
      </div>

      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Filter className="h-5 w-5" />
            Filters & Search
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground h-4 w-4" />
              <Input
                placeholder="Search by URL or title..."
                value={searchQuery}
                onChange={(event) => setSearchQuery(event.target.value)}
                className="pl-10"
              />
            </div>
            <Select
              value={statusFilter}
              onValueChange={(value) => {
                setStatusFilter(value);
              }}
            >
              <SelectTrigger>
                <SelectValue placeholder="HTTP Status" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Status Codes</SelectItem>
                <SelectItem value="2xx">2xx Success</SelectItem>
                <SelectItem value="3xx">3xx Redirect</SelectItem>
                <SelectItem value="4xx">4xx Client Error</SelectItem>
                <SelectItem value="5xx">5xx Server Error</SelectItem>
                <SelectItem value="200">200 OK</SelectItem>
                <SelectItem value="301">301 Redirect</SelectItem>
                <SelectItem value="404">404 Not Found</SelectItem>
                <SelectItem value="500">500 Server Error</SelectItem>
              </SelectContent>
            </Select>
            <Select
              value={indexabilityFilter}
              onValueChange={(value) => {
                setIndexabilityFilter(value);
              }}
            >
              <SelectTrigger>
                <SelectValue placeholder="Indexability" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Pages</SelectItem>
                <SelectItem value="indexable">Indexable</SelectItem>
                <SelectItem value="redirect">Redirect</SelectItem>
                <SelectItem value="blocked">Blocked</SelectItem>
                <SelectItem value="not_found">Not Found</SelectItem>
                <SelectItem value="error">Errors</SelectItem>
              </SelectContent>
            </Select>
            <Button variant="outline" disabled>
              <Download className="h-4 w-4 mr-2" />
              Export Data (coming soon)
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card className="glass-card border-white/10">
        <CardHeader className="flex flex-col gap-1">
          <div className="flex items-center gap-2">
            <Globe className="h-5 w-5" />
            <CardTitle>Crawled Pages ({totalPages.toLocaleString()})</CardTitle>
          </div>
          <CardDescription>Detailed view of pages captured in the latest crawl.</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          {isLoading ? (
            <div className="grid gap-3">
              {Array.from({ length: 4 }).map((_, idx) => (
                <Card key={idx} className="border-white/5">
                  <CardContent className="p-4">
                    <div className="flex items-center justify-center gap-2 text-muted-foreground">
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Loading crawled pages...
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          ) : (
            <div className="space-y-3">
              {visiblePages.map((item) => {
                const { source, statusCode, indexability, lastCrawledAt } = item;
                return (
                  <Card key={source.id ?? source.url} className="glass-card border-white/5 hover:border-primary/30 transition-colors">
                    <CardContent className="p-4">
                      <div className="flex items-start justify-between gap-4">
                        <div className="flex-1 min-w-0">
                          <div className="flex flex-wrap items-center gap-2 mb-2">
                            <span className="font-mono text-sm text-primary truncate max-w-[280px]" title={source.url}>
                              {source.url}
                            </span>
                            <Badge className={getStatusBadgeClass(statusCode)}>{statusCode ?? "—"}</Badge>
                            <Badge className={getIndexabilityBadgeClass(indexability)}>
                              <span className="flex items-center gap-1">
                                {getIndexabilityIcon(indexability)}
                                {getIndexabilityLabel(indexability)}
                              </span>
                            </Badge>
                            {typeof source.depth === "number" && (
                              <Badge variant="outline">Depth: {source.depth}</Badge>
                            )}
                          </div>
                          <div className="space-y-1">
                            <div className="font-semibold text-base truncate" title={source.title ?? undefined}>
                              {source.title || "Untitled page"}
                            </div>
                            <div className="text-xs text-muted-foreground">
                              Last crawled: {formatDateTime(lastCrawledAt)}
                            </div>
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => handleOpenDetail(item)}
                            aria-label="View page details"
                          >
                            <Eye className="h-4 w-4" />
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => window.open(source.url, "_blank")}
                            aria-label="Open page"
                          >
                            <ExternalLink className="h-4 w-4" />
                          </Button>
                        </div>
                      </div>
                      <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                        <div>
                          <div className="text-muted-foreground">Word Count</div>
                          <div className="font-medium">{formatNumber(source.word_count)}</div>
                        </div>
                        <div>
                          <div className="text-muted-foreground">Robots Allowed</div>
                          <div className="font-medium">{source.robots_allowed === false ? "No" : "Yes"}</div>
                        </div>
                        <div>
                          <div className="text-muted-foreground">Crawled At</div>
                          <div className="font-medium">{formatDateTime(source.crawled_at ?? source.last_crawled_at)}</div>
                        </div>
                        <div>
                          <div className="text-muted-foreground">Status Code</div>
                          <div className="font-medium">{statusCode ?? "Unknown"}</div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          )}

          {!isLoading && !visiblePages.length && (
            <div className="text-center py-12 text-muted-foreground flex flex-col items-center gap-3">
              <FileText className="h-12 w-12" />
              <div>No crawled pages match your current filters.</div>
            </div>
          )}

          <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 pt-2 border-t border-border/40">
            <div className="text-sm text-muted-foreground">
              Showing {Math.min(totalPages, offset + 1)}-{Math.min(totalPages, offset + visiblePages.length)} of {formatNumber(totalPages)} pages
            </div>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={handlePrev}
                disabled={currentPage === 0 || isLoading || isFetching}
              >
                Previous
              </Button>
              <div className="text-sm text-muted-foreground">
                Page {Math.min(currentPage + 1, totalPageCount)} of {totalPageCount}
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={handleNext}
                disabled={currentPage + 1 >= totalPageCount || isLoading || isFetching}
              >
                Next
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>

      {showDetailDrawer && selectedPage && (
        <div
          className="fixed inset-0 bg-black/50 flex items-end md:items-center justify-center md:justify-end z-50"
          onClick={() => setShowDetailDrawer(false)}
        >
          <Card
            className="w-full md:w-96 h-[80vh] md:h-full m-0 md:m-4 overflow-auto"
            onClick={(event) => event.stopPropagation()}
          >
            <CardHeader className="sticky top-0 bg-background z-10 border-b">
              <div className="flex items-center justify-between">
                <CardTitle className="text-lg">Page Details</CardTitle>
                <Button variant="ghost" size="sm" onClick={() => setShowDetailDrawer(false)}>
                  ✕
                </Button>
              </div>
            </CardHeader>
            <CardContent className="p-6 space-y-4">
              <div>
                <h3 className="text-sm font-medium text-muted-foreground mb-2">URL</h3>
                <p className="text-sm font-mono break-all">{selectedPage.source.url}</p>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <div className="text-sm font-medium text-muted-foreground">Status Code</div>
                  <Badge className={getStatusBadgeClass(selectedPage.statusCode)}>
                    {selectedPage.statusCode ?? "Unknown"}
                  </Badge>
                </div>
                <div>
                  <div className="text-sm font-medium text-muted-foreground">Indexability</div>
                  <Badge className={getIndexabilityBadgeClass(selectedPage.indexability)}>
                    <span className="flex items-center gap-1">
                      {getIndexabilityIcon(selectedPage.indexability)}
                      {getIndexabilityLabel(selectedPage.indexability)}
                    </span>
                  </Badge>
                </div>
              </div>
              <div>
                <div className="text-sm font-medium text-muted-foreground mb-1">Title</div>
                <p className="text-sm">{selectedPage.source.title || "Untitled page"}</p>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <div className="text-sm font-medium text-muted-foreground mb-1">Word Count</div>
                  <div className="text-sm font-medium">{formatNumber(selectedPage.source.word_count)}</div>
                </div>
                <div>
                  <div className="text-sm font-medium text-muted-foreground mb-1">Depth</div>
                  <div className="text-sm font-medium">{selectedPage.source.depth ?? "Unknown"}</div>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <div className="text-sm font-medium text-muted-foreground mb-1">Crawled At</div>
                  <div className="text-sm">{formatDateTime(selectedPage.lastCrawledAt)}</div>
                </div>
                <div>
                  <div className="text-sm font-medium text-muted-foreground mb-1">Robots Allowed</div>
                  <div className="text-sm">{selectedPage.source.robots_allowed === false ? "No" : "Yes"}</div>
                </div>
              </div>
              <div className="pt-4 border-t space-y-2">
                <h3 className="text-sm font-medium text-muted-foreground">Quick Actions</h3>
                <Button
                  variant="outline"
                  size="sm"
                  className="w-full justify-start"
                  onClick={() => window.open(selectedPage.source.url, "_blank")}
                >
                  <ExternalLink className="h-4 w-4 mr-2" />
                  Open Page
                </Button>
                <Button variant="outline" size="sm" className="w-full justify-start" disabled>
                  <FileText className="h-4 w-4 mr-2" />
                  View HTML Source (coming soon)
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
};

export default CrawledPages;