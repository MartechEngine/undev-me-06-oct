import React from "react";
import Link from "next/link";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

export default function ContentToolkitIndex({ params }: { params: Promise<{ projectId: string }> }) {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const { projectId } = (React as any).use(params as any);

  const links = [
    { title: "Content Planner", href: `/${projectId}/content-toolkit/content-planner`, description: "Plan and schedule content campaigns" },
    { title: "AI Writer", href: `/${projectId}/content-toolkit/ai-writer`, description: "Generate content with AI assistance" },
    { title: "Content Audit", href: `/${projectId}/content-toolkit/content-audit`, description: "Audit and analyze content performance" },
    { title: "Content Benchmarking", href: `/${projectId}/content-toolkit/content-benchmarking`, description: "Compare content against competitors" },
    { title: "Content Freshness", href: `/${projectId}/content-toolkit/content-freshness`, description: "Monitor content freshness and updates" },
    { title: "Asset Library", href: `/${projectId}/content-toolkit/asset-library`, description: "Manage and organize content assets" },
    { title: "Intent Analyzer", href: `/${projectId}/content-toolkit/intent-analyzer`, description: "Analyze user intent and search queries" },
    { title: "Competitor Content", href: `/${projectId}/content-toolkit/competitor-content`, description: "Analyze competitor content strategies" },
    { title: "Content Repurpose", href: `/${projectId}/content-toolkit/content-repurpose`, description: "Repurpose existing content for new channels" },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="glass-card p-6 rounded-xl">
        <PageTitle subtitle="Plan, author, analyze, and repurpose content">Content Toolkit</PageTitle>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
        {links.map((l) => (
          <Card key={l.href} className="dashboard-card-widget hover:shadow-lg transition-all duration-200 group">
            <CardHeader className="pb-3">
              <CardTitle className="text-base">{l.title}</CardTitle>
              <CardDescription className="text-xs">{l.description}</CardDescription>
            </CardHeader>
            <CardContent className="pt-0">
              <Button asChild className="w-full group-hover:bg-primary/90 transition-colors">
                <Link href={l.href}>
                  Open Tool →
                </Link>
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
