import React from "react";
import PageTitle from "@/components/common/PageTitle";
import Link from "next/link";
import { useRouteParams } from "@/lib/useRouteParams";

export default function MarketResearchIndex() {
  const { projectId } = useRouteParams<{ projectId: string }>();

  const links = [
    { title: "Competitor Research", href: `/${projectId}/market-research/competitor-research` },
    { title: "Market Explorer", href: `/${projectId}/market-research/market-explorer` },
    { title: "Brand Mentions", href: `/${projectId}/market-research/brand-mentions` },
    { title: "Performance Hub", href: `/${projectId}/market-research/performance-hub` },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="glass-card p-6 rounded-xl">
        <PageTitle subtitle="Competitor and industry analysis">
          Market Research
        </PageTitle>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
        {links.map((l) => (
          <Link key={l.href} href={l.href} className="glass-button rounded-lg border px-4 py-3 text-sm">
            {l.title}
          </Link>
        ))}
      </div>
    </div>
  );
}
