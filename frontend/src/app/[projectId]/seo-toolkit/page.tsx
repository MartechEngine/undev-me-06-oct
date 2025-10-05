import React from "react";
import Link from "next/link";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

export default function SEOToolkitIndex({ params }: { params: Promise<{ projectId: string }> }) {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const { projectId } = (React as any).use(params as any);

  const links = [
    { title: "Keyword Explorer", href: `/${projectId}/seo-toolkit/keyword-explorer`, description: "Discover new keyword opportunities" },
    { title: "Keyword Research", href: `/${projectId}/seo-toolkit/keyword-research`, description: "Research and analyze keywords" },
    { title: "Keyword Manager", href: `/${projectId}/seo-toolkit/keyword-manager`, description: "Manage and track keyword performance" },
    { title: "Content Gap Analysis", href: `/${projectId}/seo-toolkit/content-gap-analysis`, description: "Identify content opportunities" },
    { title: "Topic Ideas", href: `/${projectId}/seo-toolkit/topic-ideas`, description: "Generate content topic ideas" },
    { title: "Rank Tracker", href: `/${projectId}/seo-toolkit/rank-tracker`, description: "Track keyword rankings over time" },
    { title: "SERP Features", href: `/${projectId}/seo-toolkit/serp-features`, description: "Analyze SERP feature opportunities" },
    { title: "Local SEO", href: `/${projectId}/seo-toolkit/local-seo`, description: "Optimize for local search" },
    { title: "Competitors", href: `/${projectId}/seo-toolkit/competitors`, description: "Analyze competitor SEO strategies" },
    { title: "Backlinks", href: `/${projectId}/seo-toolkit/backlinks`, description: "Monitor and analyze backlinks" },
    { title: "Link Intersect", href: `/${projectId}/seo-toolkit/link-intersect`, description: "Find link intersection opportunities" },
    { title: "Outreach", href: `/${projectId}/seo-toolkit/outreach`, description: "Manage link building outreach" },
    { title: "Link Building", href: `/${projectId}/seo-toolkit/link-building`, description: "Build high-quality backlinks" },
    { title: "Performance Hub", href: `/${projectId}/seo-toolkit/performance-hub`, description: "Monitor overall SEO performance" },
    { title: "Site Audit", href: `/${projectId}/seo-toolkit/site-audit`, description: "Audit technical SEO issues" },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="glass-card p-6 rounded-xl">
        <PageTitle subtitle="Research, track, and optimize your search performance">SEO Toolkit</PageTitle>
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
