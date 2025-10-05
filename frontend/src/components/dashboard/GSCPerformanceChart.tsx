import React from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from "recharts";

const data = [
  { date: "Jan 1", clicks: 1200, impressions: 15000 },
  { date: "Jan 8", clicks: 1350, impressions: 16200 },
  { date: "Jan 15", clicks: 1180, impressions: 14800 },
  { date: "Jan 22", clicks: 1450, impressions: 17500 },
  { date: "Jan 29", clicks: 1620, impressions: 19200 },
  { date: "Feb 5", clicks: 1380, impressions: 16800 },
  { date: "Feb 12", clicks: 1550, impressions: 18500 },
];

export const GSCPerformanceChart: React.FC = () => {
  return (
    <Card className="glass-card border-white/10">
      <CardHeader>
        <CardTitle>GSC Performance</CardTitle>
      </CardHeader>
      <CardContent>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={data}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.1)" />
            <XAxis 
              dataKey="date" 
              stroke="rgba(255,255,255,0.6)"
              fontSize={12}
            />
            <YAxis 
              stroke="rgba(255,255,255,0.6)"
              fontSize={12}
            />
            <Tooltip 
              contentStyle={{
                backgroundColor: "rgba(0,0,0,0.8)",
                border: "1px solid rgba(255,255,255,0.1)",
                borderRadius: "8px"
              }}
            />
            <Legend />
            <Line 
              type="monotone" 
              dataKey="clicks" 
              stroke="#8b5cf6" 
              strokeWidth={2}
              dot={{ fill: "#8b5cf6", strokeWidth: 2, r: 4 }}
            />
            <Line 
              type="monotone" 
              dataKey="impressions" 
              stroke="#06b6d4" 
              strokeWidth={2}
              dot={{ fill: "#06b6d4", strokeWidth: 2, r: 4 }}
            />
          </LineChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  );
};