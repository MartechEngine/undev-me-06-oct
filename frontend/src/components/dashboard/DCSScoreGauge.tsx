import React from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { TrendingUp, TrendingDown } from "lucide-react";
import { cn } from "@/lib/utils";

interface DCSScoreGaugeProps {
  score: number;
  trend: "up" | "down" | "neutral";
  trendValue: number;
}

export const DCSScoreGauge: React.FC<DCSScoreGaugeProps> = ({ 
  score, 
  trend, 
  trendValue 
}) => {
  const circumference = 2 * Math.PI * 45;
  const strokeDasharray = `${(score / 100) * circumference} ${circumference}`;

  return (
    <Card className="glass-card border-white/10">
      <CardHeader>
        <CardTitle className="text-center">DCS Score</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col items-center">
        <div className="relative w-32 h-32">
          <svg className="w-32 h-32 transform -rotate-90" viewBox="0 0 100 100">
            <circle
              cx="50"
              cy="50"
              r="45"
              stroke="currentColor"
              strokeWidth="8"
              fill="transparent"
              className="text-muted opacity-20"
            />
            <circle
              cx="50"
              cy="50"
              r="45"
              stroke="currentColor"
              strokeWidth="8"
              fill="transparent"
              strokeDasharray={strokeDasharray}
              strokeLinecap="round"
              className={cn(
                "transition-all duration-1000 ease-out",
                score >= 80 ? "text-green-500" : 
                score >= 60 ? "text-yellow-500" : "text-red-500"
              )}
            />
          </svg>
          <div className="absolute inset-0 flex items-center justify-center">
            <div className="text-center">
              <div className="text-3xl font-bold">{score}</div>
              <div className="text-sm text-muted-foreground">/100</div>
            </div>
          </div>
        </div>
        
        <div className="flex items-center gap-2 mt-4">
          {trend === "up" ? (
            <TrendingUp className="h-4 w-4 text-green-500" />
          ) : trend === "down" ? (
            <TrendingDown className="h-4 w-4 text-red-500" />
          ) : null}
          <span className={cn(
            "text-sm",
            trend === "up" ? "text-green-500" : 
            trend === "down" ? "text-red-500" : "text-muted-foreground"
          )}>
            {trend === "up" ? "+" : trend === "down" ? "-" : ""}{trendValue} vs last audit
          </span>
        </div>
      </CardContent>
    </Card>
  );
};