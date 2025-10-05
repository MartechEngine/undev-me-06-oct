import React from "react";
import Link from "next/link";
import PageTitle from "@/components/common/PageTitle";

export default function SocialAdsIndex({ params }: { params: Promise<{ projectId: string }> }) {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const { projectId } = (React as any).use(params as any);

  const links = [
    { title: "AI Creative Studio", href: `/${projectId}/social-ads/AICreativeStudio` },
    { title: "Social Planner", href: `/${projectId}/social-ads/SocialPlanner` },
    { title: "Brand Voice", href: `/${projectId}/social-ads/BrandVoice` },
    { title: "Viral Predictor", href: `/${projectId}/social-ads/ViralPredictor` },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="glass-card p-6 rounded-xl">
        <PageTitle subtitle="Create and plan social and ads content">
          Social & Ads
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
