"use client";

import React from "react";
import Link from "next/link";
import { useNumericParam, useRouteParams } from "@/lib/useRouteParams";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { useKeywordCompetitors } from "@/hooks/useApi";

const CompetitorsPage = () => {
  const { projectId, keywordId } = useRouteParams<{ projectId: string; keywordId: string }>();
  const kwIdNum = useNumericParam('keywordId') || 0;
  const { data, isLoading } = useKeywordCompetitors(kwIdNum, 10);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-semibold">Competitors</h1>
          <p className="text-muted-foreground">Top competitor positions from the latest check</p>
        </div>
        <Link href={`/${projectId}/seo-toolkit/rank-tracker`} className="text-sm underline">Back to Rank Tracker</Link>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Overview</CardTitle>
          <CardDescription>Latest competitor snapshot</CardDescription>
        </CardHeader>
        <CardContent>
          {data ? (
            <div className="text-sm text-muted-foreground">Total competitors: {data.total_competitors} · Check date: {data.check_date}</div>
          ) : (
            <div className="text-sm text-muted-foreground">{isLoading ? "Loading..." : "No data."}</div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Competitor Positions</CardTitle>
          <CardDescription>Top 10 results</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-3">
            {data?.competitors?.length ? (
              data.competitors.map((c, idx) => (
                <div key={idx} className="flex items-center justify-between p-3 rounded-lg glass-button">
                  <div className="space-y-1">
                    <div className="font-medium">{c.domain}</div>
                    <div className="text-xs text-muted-foreground">{c.title || c.description || c.url || "—"}</div>
                  </div>
                  <div className="text-sm">
                    Pos: <strong>{c.position ?? "—"}</strong>
                  </div>
                </div>
              ))
            ) : (
              <div className="text-sm text-muted-foreground">{isLoading ? "Loading..." : "No competitors found."}</div>
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default CompetitorsPage;
