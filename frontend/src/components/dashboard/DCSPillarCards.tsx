import React from "react";
import { Card } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { TrendingUp, TrendingDown, Search, Zap, Shield, Globe } from "lucide-react";
import { cn } from "@/lib/utils";

interface Pillar {
  name: string;
  score: number;
  trend: "up" | "down" | "neutral";
  trendValue: number;
  icon: React.ReactNode;
  topIssue: string;
}

interface DCSPillarCardsProps {
  pillars?: Partial<Record<string, { score: number; trend_value: number; top_issue: string }>>;
}

export const DCSPillarCards: React.FC<DCSPillarCardsProps> = ({ pillars: apiPillars }) => {
  const defaultPillars: Pillar[] = [
    {
      name: "Crawlability",
      score: apiPillars?.crawlability?.score ?? 0,
      trend: (apiPillars?.crawlability?.trend_value ?? 0) >= 0 ? "up" : "down",
      trendValue: Math.abs(apiPillars?.crawlability?.trend_value ?? 0),
      icon: <Search className="h-5 w-5" />,
      topIssue: apiPillars?.crawlability?.top_issue ?? "No issues detected"
    },
    {
      name: "Performance",
      score: apiPillars?.performance?.score ?? 0,
      trend: (apiPillars?.performance?.trend_value ?? 0) >= 0 ? "up" : "down",
      trendValue: Math.abs(apiPillars?.performance?.trend_value ?? 0),
      icon: <Zap className="h-5 w-5" />,
      topIssue: apiPillars?.performance?.top_issue ?? "No issues detected"
    },
    {
      name: "Security",
      score: apiPillars?.security?.score ?? 0,
      trend: (apiPillars?.security?.trend_value ?? 0) >= 0 ? "up" : "down",
      trendValue: Math.abs(apiPillars?.security?.trend_value ?? 0),
      icon: <Shield className="h-5 w-5" />,
      topIssue: apiPillars?.security?.top_issue ?? "No issues detected"
    },
    {
      name: "Indexability",
      score: apiPillars?.indexability?.score ?? 0,
      trend: (apiPillars?.indexability?.trend_value ?? 0) >= 0 ? "up" : "down",
      trendValue: Math.abs(apiPillars?.indexability?.trend_value ?? 0),
      icon: <Globe className="h-5 w-5" />,
      topIssue: apiPillars?.indexability?.top_issue ?? "No issues detected"
    }
  ];
  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
      {defaultPillars.map((pillar) => (
        <Card 
          key={pillar.name} 
          className="glass-card border-white/10 hover:bg-white/5 transition-all duration-300 cursor-pointer group p-3"
        >
          <div className="space-y-2">
            {/* Header with icon and trend */}
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <div className="p-1.5 rounded-md glass-button">
                  {pillar.icon}
                </div>
                <h4 className="text-xs font-medium truncate">{pillar.name}</h4>
              </div>
              <div className="flex items-center gap-1">
                {pillar.trend === "up" ? (
                  <TrendingUp className="h-3 w-3 text-green-500" />
                ) : pillar.trend === "down" ? (
                  <TrendingDown className="h-3 w-3 text-red-500" />
                ) : null}
                <span className={cn(
                  "text-xs",
                  pillar.trend === "up" ? "text-green-500" : 
                  pillar.trend === "down" ? "text-red-500" : "text-muted-foreground"
                )}>
                  {pillar.trend === "up" ? "+" : pillar.trend === "down" ? "-" : ""}{pillar.trendValue}
                </span>
              </div>
            </div>

            {/* Score */}
            <div className="flex items-end gap-1">
              <span className="text-xl font-bold">{pillar.score}</span>
              <span className="text-xs text-muted-foreground mb-0.5">/100</span>
            </div>

            {/* Progress bar */}
            <Progress value={pillar.score} className="h-1.5" />

            {/* Hover info */}
            <div className="opacity-0 group-hover:opacity-100 transition-opacity duration-300">
              <p className="text-xs text-muted-foreground truncate">{pillar.topIssue}</p>
            </div>
          </div>
        </Card>
      ))}
    </div>
  );
};