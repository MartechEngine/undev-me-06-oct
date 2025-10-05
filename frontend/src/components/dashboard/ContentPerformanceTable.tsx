import React from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { ExternalLink, TrendingUp, AlertTriangle } from "lucide-react";

export const ContentPerformanceTable: React.FC = () => {
  const pages = [
    {
      url: "/blog/seo-guide",
      title: "Complete SEO Guide 2024",
      traffic: "2,847",
      keywords: 23,
      issues: 2,
      status: "good" as const
    },
    {
      url: "/services/audit",
      title: "SEO Audit Services",
      traffic: "1,234",
      keywords: 45,
      issues: 0,
      status: "excellent" as const
    },
    {
      url: "/landing/tools",
      title: "SEO Tools Landing",
      traffic: "987",
      keywords: 12,
      issues: 5,
      status: "needs-work" as const
    },
    {
      url: "/blog/content-strategy",
      title: "Content Strategy Guide",
      traffic: "756",
      keywords: 18,
      issues: 1,
      status: "good" as const
    }
  ];

  const getStatusBadge = (status: string, issues: number) => {
    if (issues === 0) return <Badge className="bg-emerald-500/20 text-emerald-400 border-emerald-500/50">Excellent</Badge>;
    if (issues <= 2) return <Badge className="bg-yellow-500/20 text-yellow-400 border-yellow-500/50">Good</Badge>;
    return <Badge className="bg-red-500/20 text-red-400 border-red-500/50">Needs Work</Badge>;
  };

  const getActionButton = (issues: number) => {
    if (issues === 0) {
      return (
        <Button variant="ghost" size="sm" className="text-primary hover:bg-primary/20">
          Expand
        </Button>
      );
    }
    return (
      <Button variant="ghost" size="sm" className="text-orange-400 hover:bg-orange-400/20">
        {issues > 2 ? "Fix" : "Optimize"}
      </Button>
    );
  };

  return (
    <Card className="glass-card border-white/10">
      <CardHeader>
        <CardTitle>Content Performance</CardTitle>
        <CardDescription>
          Top performing pages and optimization opportunities
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-3">
          {/* Table Header */}
          <div className="grid grid-cols-6 gap-4 text-sm text-muted-foreground font-medium border-b border-white/10 pb-2">
            <div className="col-span-2">Page</div>
            <div>Traffic</div>
            <div>Keywords</div>
            <div>Status</div>
            <div>Actions</div>
          </div>
          
          {/* Table Rows */}
          {pages.map((page, index) => (
            <div key={index} className="grid grid-cols-6 gap-4 items-center p-3 rounded-lg glass-button hover:bg-white/5 transition-all">
              <div className="col-span-2">
                <div className="font-medium">{page.title}</div>
                <div className="text-sm text-muted-foreground flex items-center gap-1">
                  {page.url}
                  <ExternalLink size={12} />
                </div>
              </div>
              
              <div className="flex items-center gap-1">
                <TrendingUp size={14} className="text-emerald-400" />
                <span className="font-medium">{page.traffic}</span>
                <span className="text-xs text-muted-foreground">visits</span>
              </div>
              
              <div>
                <span className="font-medium">{page.keywords}</span>
                <span className="text-xs text-muted-foreground ml-1">keywords</span>
              </div>
              
              <div className="flex items-center gap-2">
                {getStatusBadge(page.status, page.issues)}
                {page.issues > 0 && (
                  <span className="text-xs text-orange-400">{page.issues} issues</span>
                )}
              </div>
              
              <div>
                {getActionButton(page.issues)}
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
};