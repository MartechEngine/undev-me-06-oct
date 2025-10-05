import React from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ArrowUpRight, Target, TrendingUp, AlertTriangle } from "lucide-react";

interface Recommendation {
  id: string;
  title: string;
  description: string;
  cta: string;
  icon: React.ReactNode;
  priority: "high" | "medium" | "low";
}

const recommendations: Recommendation[] = [
  {
    id: "1",
    title: "Striking Distance Keywords",
    description: "15 keywords ranking 11-20 could move to page 1 with optimization",
    cta: "View Keywords",
    icon: <Target className="h-4 w-4" />,
    priority: "high"
  },
  {
    id: "2",
    title: "Content Gap Opportunities",
    description: "Your competitors rank for 42 keywords you're missing",
    cta: "Analyze Gaps",
    icon: <TrendingUp className="h-4 w-4" />,
    priority: "medium"
  },
  {
    id: "3",
    title: "Technical Issues",
    description: "8 critical technical issues need immediate attention",
    cta: "Fix Issues",
    icon: <AlertTriangle className="h-4 w-4" />,
    priority: "high"
  }
];

export const AIRecommendationsFeed: React.FC = () => {
  return (
    <Card className="glass-card border-white/10">
      <CardHeader>
        <CardTitle>AI Recommendations</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          {recommendations.map((rec) => (
            <div 
              key={rec.id}
              className="p-4 rounded-lg glass-button border border-white/5 hover:bg-white/5 transition-all duration-300"
            >
              <div className="flex items-start justify-between gap-4">
                <div className="flex gap-3 flex-1">
                  <div className={`p-2 rounded-lg ${
                    rec.priority === "high" ? "bg-red-500/20 text-red-400" :
                    rec.priority === "medium" ? "bg-yellow-500/20 text-yellow-400" :
                    "bg-green-500/20 text-green-400"
                  }`}>
                    {rec.icon}
                  </div>
                  <div className="flex-1">
                    <h4 className="font-medium text-sm mb-1">{rec.title}</h4>
                    <p className="text-xs text-muted-foreground">{rec.description}</p>
                  </div>
                </div>
                <Button size="sm" variant="outline" className="shrink-0">
                  {rec.cta}
                  <ArrowUpRight className="h-3 w-3 ml-1" />
                </Button>
              </div>
            </div>
          ))}
        </div>
      </CardContent>
    </Card>
  );
};