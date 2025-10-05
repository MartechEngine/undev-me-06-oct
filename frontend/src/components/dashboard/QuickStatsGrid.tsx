import React from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { TrendingUp, TrendingDown, Clock, AlertTriangle } from "lucide-react";

interface StatCardProps {
  title: string;
  value: string;
  trend: {
    value: string;
    direction: "up" | "down";
  };
  description: string;
}

const StatCard: React.FC<StatCardProps> = ({ title, value, trend, description }) => {
  return (
    <Card className="glass-card border-white/10">
      <CardHeader className="pb-2">
        <CardDescription>{title}</CardDescription>
        <CardTitle className="text-2xl font-bold">{value}</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="flex items-center gap-1 text-sm">
          {trend.direction === "up" ? (
            <TrendingUp size={14} className="text-emerald-400" />
          ) : (
            <TrendingDown size={14} className="text-red-400" />
          )}
          <span className={trend.direction === "up" ? "text-emerald-400" : "text-red-400"}>
            {trend.value}
          </span>
          <span className="text-muted-foreground">{description}</span>
        </div>
      </CardContent>
    </Card>
  );
};

export const QuickStatsGrid: React.FC = () => {
  const stats = [
    {
      title: "Total Keywords",
      value: "1,247",
      trend: { value: "+23", direction: "up" as const },
      description: "this week"
    },
    {
      title: "Backlinks",
      value: "8,934",
      trend: { value: "+156", direction: "up" as const },
      description: "this month"
    },
    {
      title: "Pages Crawled",
      value: "2,847",
      trend: { value: "Last: 2h ago", direction: "up" as const },
      description: ""
    },
    {
      title: "Issues Found",
      value: "34",
      trend: { value: "-12", direction: "down" as const },
      description: "resolved"
    }
  ];

  return (
    <div className="grid grid-cols-4 gap-4">
      {stats.map((stat) => (
        <StatCard key={stat.title} {...stat} />
      ))}
    </div>
  );
};