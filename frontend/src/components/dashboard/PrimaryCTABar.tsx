'use client';

import React from "react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Search, Activity, Target, PenTool } from "lucide-react";
import { useRouter } from "next/navigation";

const PrimaryCTABar: React.FC<{ projectId: string }> = ({ projectId }) => {
  const router = useRouter();

  const primaryActions = [
    {
      title: "Run New Audit",
      description: "Comprehensive DCS & ACS analysis",
      icon: <Activity size={20} />,
      onClick: () => router.push(`/${projectId}/dcs-acs/audit-dashboard`),
      variant: "default" as const,
    },
    {
      title: "Track New Keywords", 
      description: "Monitor ranking performance",
      icon: <Search size={20} />,
      onClick: () => router.push(`/${projectId}/seo-toolkit/KeywordResearch`),
      variant: "outline" as const,
    },
    {
      title: "Analyze Competitor",
      description: "Deep competitive insights", 
      icon: <Target size={20} />,
      onClick: () => router.push(`/${projectId}/market-research/CompetitorResearch`),
      variant: "outline" as const,
    },
    {
      title: "Create Content",
      description: "AI-powered content generation",
      icon: <PenTool size={20} />,
      onClick: () => router.push(`/${projectId}/content-toolkit/AIWriter`),
      variant: "outline" as const,
    },
  ];

  return (
    <Card className="p-6 mb-8">
      <div className="flex flex-col lg:flex-row gap-4">
        {primaryActions.map((action, index) => (
          <Button
            key={index}
            variant={action.variant}
            size="lg"
            onClick={action.onClick}
            className="flex-1 h-auto p-4 flex-col items-start justify-start text-left"
          >
            <div className="flex items-center gap-3 w-full">
              {action.icon}
              <div className="flex-1">
                <div className="font-semibold">{action.title}</div>
                <div className="text-sm text-muted-foreground mt-1">
                  {action.description}
                </div>
              </div>
            </div>
          </Button>
        ))}
      </div>
    </Card>
  );
};

export default PrimaryCTABar;