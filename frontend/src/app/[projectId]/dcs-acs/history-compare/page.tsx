"use client";

import React, { useEffect, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { 
  History, 
  TrendingUp, 
  TrendingDown, 
  Minus,
  GitCompare,
  Calendar,
  CheckCircle,
  XCircle,
  BarChart3
} from "lucide-react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useRecentScans } from "@/hooks/useApi";

const HistoryCompare = () => {
  const params = useParams<{ projectId: string }>();
  const projectId = Number(params?.projectId || 0);
  const router = useRouter();
  const searchParams = useSearchParams();
  const [baseAudit, setBaseAudit] = useState<string>(searchParams?.get("baseScanId") || "");
  const [compareAudit, setCompareAudit] = useState<string>(searchParams?.get("compareScanId") || "");
  const [comparisonReady, setComparisonReady] = useState(false);
  const recent = useRecentScans(projectId || 0);
  const auditHistory = Array.isArray(recent.data?.scans) ? recent.data!.scans.slice(0, 12).map((s) => {
    const created = s.created_at ? new Date(s.created_at).toLocaleDateString() : "";
    return { id: String(s.scan_id), date: created, score: s.dcs_score ?? 0, issues: 0, label: String(s.scan_id).slice(0, 8) };
  }) : [];

  // Reflect selections in URL without polluting history
  useEffect(() => {
    const current = searchParams?.toString() || "";
    const sp = new URLSearchParams(current);
    if (baseAudit) sp.set("baseScanId", baseAudit); else sp.delete("baseScanId");
    if (compareAudit) sp.set("compareScanId", compareAudit); else sp.delete("compareScanId");
    const next = `${window.location.pathname}${sp.toString() ? `?${sp.toString()}` : ""}`;
    router.replace(next);
  }, [baseAudit, compareAudit, router, searchParams]);

  const handleCompare = () => {
    if (baseAudit && compareAudit) {
      setComparisonReady(true);
    }
  };

  const comparisonData = {
    scoreChange: {
      from: 78,
      to: 87,
      difference: 9,
      trend: "up"
    },
    categoryChanges: [
      { name: "Technical", from: 15, to: 17, max: 20, change: 2 },
      { name: "Content", from: 14, to: 16, max: 20, change: 2 },
      { name: "Authority", from: 12, to: 15, max: 20, change: 3 },
      { name: "Experience", from: 18, to: 20, max: 20, change: 2 },
      { name: "Schema", from: 19, to: 19, max: 20, change: 0 },
    ],
    newIssues: [
      {
        title: "Mobile page speed decreased",
        severity: "High",
        category: "Experience",
        affectedPages: 12,
        description: "Several pages now loading slower on mobile devices"
      },
      {
        title: "New 404 errors detected",
        severity: "Critical", 
        category: "Technical",
        affectedPages: 5,
        description: "Broken internal links creating 404 responses"
      },
      {
        title: "Missing alt text on new images",
        severity: "Medium",
        category: "Content", 
        affectedPages: 8,
        description: "Recently added images lack descriptive alt attributes"
      },
    ],
    resolvedIssues: [
      {
        title: "Fixed HTTPS redirect issues",
        severity: "Critical",
        category: "Technical",
        affectedPages: 23,
        description: "Properly implemented HTTPS redirects across all pages"
      },
      {
        title: "Optimized Core Web Vitals",
        severity: "High", 
        category: "Experience",
        affectedPages: 15,
        description: "Improved LCP and CLS scores through optimization"
      },
      {
        title: "Added structured data markup",
        severity: "Medium",
        category: "Schema",
        affectedPages: 18,
        description: "Implemented Article and Organization schema"
      },
      {
        title: "Fixed duplicate title tags",
        severity: "Medium",
        category: "Content",
        affectedPages: 7,
        description: "Created unique title tags for previously duplicated pages"
      },
    ],
  };

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case "Critical": return "bg-red-500/20 text-red-400 border-red-500/50";
      case "High": return "bg-orange-500/20 text-orange-400 border-orange-500/50";
      case "Medium": return "bg-yellow-500/20 text-yellow-400 border-yellow-500/50";
      default: return "bg-gray-500/20 text-gray-400 border-gray-500/50";
    }
  };

  const getTrendIcon = (change: number) => {
    if (change > 0) return <TrendingUp className="h-4 w-4 text-emerald-400" />;
    if (change < 0) return <TrendingDown className="h-4 w-4 text-red-400" />;
    return <Minus className="h-4 w-4 text-gray-400" />;
  };

  const getTrendColor = (change: number) => {
    if (change > 0) return "text-emerald-400";
    if (change < 0) return "text-red-400";
    return "text-gray-400";
  };

  return (
    <div className="p-6 md:p-8 space-y-8 animate-fade-in">
      <div className="flex justify-between items-start">
        <div>
          <PageTitle subtitle="Compare audit results across different time periods to track improvements and identify new issues.">
            History & Compare
          </PageTitle>
        </div>
      </div>

      {/* Audit Selection */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <GitCompare className="h-5 w-5" />
            Audit Comparison Setup
          </CardTitle>
          <CardDescription>
            Select two audits to compare and analyze the changes between them
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-end">
            <div className="space-y-2">
              <label className="text-sm font-medium">Base Audit (From)</label>
              <Select value={baseAudit} onValueChange={setBaseAudit}>
                <SelectTrigger>
                  <SelectValue placeholder="Select base audit" />
                </SelectTrigger>
                <SelectContent>
                  {auditHistory.map((audit) => (
                    <SelectItem key={audit.id} value={audit.id}>
                      <div className="flex items-center justify-between w-full">
                        <span>{audit.label}</span>
                        <span className="text-muted-foreground ml-2">{audit.date}</span>
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <label className="text-sm font-medium">Compare Audit (To)</label>
              <Select value={compareAudit} onValueChange={setCompareAudit}>
                <SelectTrigger>
                  <SelectValue placeholder="Select comparison audit" />
                </SelectTrigger>
                <SelectContent>
                  {auditHistory.map((audit) => (
                    <SelectItem key={audit.id} value={audit.id}>
                      <div className="flex items-center justify-between w-full">
                        <span>{audit.label}</span>
                        <span className="text-muted-foreground ml-2">{audit.date}</span>
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <Button 
              onClick={handleCompare}
              disabled={!baseAudit || !compareAudit || baseAudit === compareAudit}
            >
              <GitCompare className="h-4 w-4 mr-2" />
              Compare Audits
            </Button>
          </div>
        </CardContent>
      </Card>

      {comparisonReady && (
        <>
          {/* Score Changes Overview */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <BarChart3 className="h-5 w-5" />
                Score Changes Overview
              </CardTitle>
              <CardDescription>
                Overall DCS score progression and category-level improvements
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Overall Score Change */}
                <Card>
                  <CardContent className="p-6 text-center">
                    <div className="text-sm font-medium text-muted-foreground mb-2">Overall DCS Score</div>
                    <div className="flex items-center justify-center gap-4 mb-4">
                      <div className="text-2xl font-bold">{comparisonData.scoreChange.from}</div>
                      <div className="flex items-center gap-1">
                        {getTrendIcon(comparisonData.scoreChange.difference)}
                        <span className={`font-bold ${getTrendColor(comparisonData.scoreChange.difference)}`}>
                          {comparisonData.scoreChange.difference > 0 ? '+' : ''}{comparisonData.scoreChange.difference}
                        </span>
                      </div>
                      <div className="text-2xl font-bold">{comparisonData.scoreChange.to}</div>
                    </div>
                    <Badge className="bg-emerald-500/20 text-emerald-400 border-emerald-500/50">
                      {Math.round((comparisonData.scoreChange.difference / comparisonData.scoreChange.from) * 100)}% improvement
                    </Badge>
                  </CardContent>
                </Card>

                {/* Category Changes */}
                <div className="space-y-3">
                  <div className="text-sm font-medium mb-3">Category Score Changes</div>
                  {comparisonData.categoryChanges.map((category, index) => (
                    <div key={index} className="flex items-center justify-between p-3 rounded-lg bg-background/30">
                      <div className="flex items-center gap-3">
                        <span className="font-medium">{category.name}</span>
                        <div className="flex items-center gap-1 text-sm">
                          <span>{category.from}</span>
                          {getTrendIcon(category.change)}
                          <span>{category.to}</span>
                          <span className="text-muted-foreground">/{category.max}</span>
                        </div>
                      </div>
                      {category.change !== 0 && (
                        <Badge variant="outline" className={getTrendColor(category.change)}>
                          {category.change > 0 ? '+' : ''}{category.change}
                        </Badge>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Changes Comparison */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* New Issues */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <XCircle className="h-5 w-5 text-red-400" />
                  New Issues ({comparisonData.newIssues.length})
                </CardTitle>
                <CardDescription>
                  Issues that appeared in the newer audit
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {comparisonData.newIssues.map((issue, index) => (
                    <Card key={index} className="border-l-4 border-l-red-500/50">
                      <CardContent className="p-4">
                        <div className="flex items-start justify-between mb-2">
                          <div className="flex items-center gap-2">
                            <Badge className={getSeverityColor(issue.severity)}>
                              {issue.severity}
                            </Badge>
                            <Badge variant="outline">{issue.category}</Badge>
                          </div>
                          <div className="text-sm text-muted-foreground">
                            {issue.affectedPages} pages
                          </div>
                        </div>
                        <h3 className="font-semibold mb-1">{issue.title}</h3>
                        <p className="text-sm text-muted-foreground">{issue.description}</p>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Resolved Issues */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <CheckCircle className="h-5 w-5 text-emerald-400" />
                  Resolved Issues ({comparisonData.resolvedIssues.length})
                </CardTitle>
                <CardDescription>
                  Issues that were fixed between audits
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {comparisonData.resolvedIssues.map((issue, index) => (
                    <Card key={index} className="border-l-4 border-l-emerald-500/50">
                      <CardContent className="p-4">
                        <div className="flex items-start justify-between mb-2">
                          <div className="flex items-center gap-2">
                            <Badge className={getSeverityColor(issue.severity)}>
                              {issue.severity}
                            </Badge>
                            <Badge variant="outline">{issue.category}</Badge>
                          </div>
                          <div className="text-sm text-muted-foreground">
                            {issue.affectedPages} pages
                          </div>
                        </div>
                        <h3 className="font-semibold mb-1">{issue.title}</h3>
                        <p className="text-sm text-muted-foreground">{issue.description}</p>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </>
      )}

      {/* Audit History Timeline */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <History className="h-5 w-5" />
            Audit History Timeline
          </CardTitle>
          <CardDescription>
            Historical view of all site audits and their key metrics
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {auditHistory.map((audit, _index) => (
              <div key={audit.id} className="flex items-center gap-4 p-4 rounded-lg bg-background/30">
                <div className="flex items-center gap-3 flex-1">
                  <Calendar className="h-5 w-5 text-muted-foreground" />
                  <div>
                    <div className="font-semibold">{audit.label}</div>
                    <div className="text-sm text-muted-foreground">{audit.date}</div>
                  </div>
                </div>
                <div className="flex items-center gap-6">
                  <div className="text-center">
                    <div className="text-lg font-bold">{audit.score}</div>
                    <div className="text-xs text-muted-foreground">DCS Score</div>
                  </div>
                  <div className="text-center">
                    <div className="text-lg font-bold">{audit.issues}</div>
                    <div className="text-xs text-muted-foreground">Issues</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default HistoryCompare;