"use client";

import React from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { AlertTriangle, Brain, Gauge, LayoutDashboard, ListChecks, Map, PaintBucket, ScrollText, Sparkles, SparklesIcon, Split, Workflow } from "lucide-react";

type ModuleStatus = "available" | "coming_soon" | "behind_feature_flag" | "disabled";

interface ModuleCard {
  id: string;
  title: string;
  description: string;
  icon: React.ReactNode;
  status: ModuleStatus;
  href?: string;
  help?: string;
}

const statusBadge = (status: ModuleStatus) => {
  switch (status) {
    case "available":
      return <Badge variant="outline" className="bg-emerald-500/10 text-emerald-400 border-emerald-500/40">Live</Badge>;
    case "coming_soon":
      return <Badge variant="outline" className="bg-amber-500/10 text-amber-400 border-amber-500/40">Planned</Badge>;
    case "behind_feature_flag":
      return <Badge variant="outline" className="bg-blue-500/10 text-blue-400 border-blue-500/40">Feature Flag</Badge>;
    default:
      return <Badge variant="outline" className="bg-slate-500/10 text-slate-300 border-slate-500/40">Unavailable</Badge>;
  }
};

export default function ModuleGridClient({ projectId }: { projectId: string }) {
  const projectIdNum = Number(projectId);
  const { data } = useQuery({
    queryKey: ["project-settings", projectIdNum],
    queryFn: async () => (await api.projects.getSettings(projectIdNum)).data,
    enabled: !!projectIdNum,
    staleTime: 2 * 60_000,
  });

  const settings = (data?.settings ?? {}) as Record<string, unknown>;
  const modules = (settings["modules"] as Record<string, boolean>) || {};
  // Default all modules to true unless explicitly disabled by backend
  const flags: Record<string, boolean> = {
    dcs: true,
    acs: true,
    visual_health: true,
    ai_summary: true,
    ...modules,
  };

  const baseCards: ModuleCard[] = [
    {
      id: "audit-dashboard",
      title: "Audit Dashboard",
      description: "Run scans, monitor orchestration progress, and review critical issues.",
      icon: <LayoutDashboard className="h-5 w-5 text-primary" />,
      status: "available",
      href: `/${projectId}/dcs-acs/audit-dashboard`,
    },
    {
      id: "issues",
      title: "Issues",
      description: "View prioritized audit findings with evidence and suggested remediations.",
      icon: <ListChecks className="h-5 w-5 text-orange-400" />,
      status: "available",
      href: `/${projectId}/dcs-acs/issues`,
    },
    {
      id: "acs-deep-dive",
      title: "ACS Deep Dive",
      description: "Inspect AI Citation Score signals, schema readiness, and bot activity.",
      icon: <Brain className="h-5 w-5 text-cyan-400" />,
      status: "available",
      href: `/${projectId}/dcs-acs/acs-deep-dive`,
    },
    {
      id: "ai-summary",
      title: "AI Summary",
      description: "High-level AI assistant summary and recommended next actions.",
      icon: <SparklesIcon className="h-5 w-5 text-purple-400" />,
      status: "coming_soon",
      help: "Wiring in progress – depends on enrichment artifact exposure.",
      href: `/${projectId}/dcs-acs/ai-summary`,
    },
    {
      id: "visual-health",
      title: "Visual Health Check",
      description: "Review Core Web Vitals and screenshot evidence from recent scans.",
      icon: <Gauge className="h-5 w-5 text-emerald-400" />,
      status: "available",
      href: `/${projectId}/dcs-acs/visual-health-check`,
    },
    {
      id: "llm-txt",
      title: "LLM.txt Generator",
      description: "Draft and iterate on project-specific llm.txt guidance for AI crawlers.",
      icon: <ScrollText className="h-5 w-5 text-slate-300" />,
      status: "behind_feature_flag",
      help: "Requires USE_VERTEX_AI_ENRICHMENT or local LLM parity.",
      href: `/${projectId}/dcs-acs/llm-txt-generator`,
    },
    {
      id: "schema-manager",
      title: "Schema Manager",
      description: "Centralized schema inventory (coming soon).",
      icon: <Workflow className="h-5 w-5 text-slate-300" />,
      status: "coming_soon",
      help: "Planned after schema ingestion backlog is cleared.",
    },
    {
      id: "on-page-checker",
      title: "On-Page Checker",
      description: "Pixel-perfect audit and AI overlays (requires screenshot download APIs).",
      icon: <PaintBucket className="h-5 w-5 text-slate-300" />,
      status: "behind_feature_flag",
      help: "Depends on visual-evidence download endpoint.",
    },
    {
      id: "crawled-pages",
      title: "Crawled Pages",
      description: "Inspect crawl coverage, canonical mapping, and freshness states.",
      icon: <Map className="h-5 w-5 text-slate-300" />,
      status: "disabled",
      help: "Awaiting crawl manifest API stabilization.",
    },
    {
      id: "history-compare",
      title: "History & Compare",
      description: "Compare historical scans and credit usage trends.",
      icon: <Split className="h-5 w-5 text-slate-300" />,
      status: "coming_soon",
      help: "Requires scan history API refresh and charting baseline.",
    },
    {
      id: "competitive-snapshot",
      title: "Competitive Snapshot",
      description: "Benchmark against competitors across ACS factors.",
      icon: <Sparkles className="h-5 w-5 text-cyan-300" />,
      status: "available",
      href: `/${projectId}/dcs-acs/competitive-snapshot`,
    },
  ];

  const gatedCards: ModuleCard[] = baseCards.map((card) => {
    const out: ModuleCard = { ...card };
    // Apply feature flags
    if (["audit-dashboard", "issues"].includes(card.id)) {
      if (!flags.dcs) out.status = "behind_feature_flag";
    }
    if (["acs-deep-dive", "competitive-snapshot"].includes(card.id)) {
      if (!flags.acs) out.status = "behind_feature_flag";
    }
    if (["visual-health"].includes(card.id)) {
      if (!flags.visual_health) out.status = "behind_feature_flag";
    }
    if (["ai-summary"].includes(card.id)) {
      out.status = flags.ai_summary ? "available" : "behind_feature_flag";
    }
    return out;
  });

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-3 gap-4">
      {gatedCards.map((card) => (
        <Card key={card.id} className="glass-card border border-border/50">
          <CardHeader className="space-y-2">
            <div className="flex items-center justify-between">
              <CardTitle className="flex items-center gap-2 text-base">
                {card.icon}
                {card.title}
              </CardTitle>
              {statusBadge(card.status)}
            </div>
            <CardDescription>{card.description}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            {card.href && card.status === "available" ? (
              <Link
                href={card.href}
                className="glass-button rounded-lg border px-3 py-2 text-sm text-center"
              >
                Open
              </Link>
            ) : (
              <div className="rounded-lg border border-dashed border-border/60 px-3 py-2 text-sm text-muted-foreground">
                {card.status === 'behind_feature_flag' ? 'Disabled by project settings' : 'Coming soon'}
              </div>
            )}
            {card.help && (
              <div className="flex items-start gap-2 rounded-md bg-muted/40 px-3 py-2 text-xs text-muted-foreground">
                <AlertTriangle className="h-4 w-4 flex-shrink-0" />
                <span>{card.help}</span>
              </div>
            )}
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
