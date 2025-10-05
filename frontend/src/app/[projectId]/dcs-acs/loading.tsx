import React from 'react';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import PageTitle from '@/components/common/PageTitle';

export default function Loading() {
  return (
    <div className="space-y-6 animate-fade-in">
      <PageTitle subtitle="Loading audit modules and latest results">DCS & ACS</PageTitle>
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {Array.from({ length: 6 }).map((_, i) => (
          <Card key={i} className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>
                <div className="h-4 w-40 bg-muted rounded animate-pulse" />
              </CardTitle>
              <CardDescription>
                <div className="h-3 w-56 bg-muted/70 rounded animate-pulse" />
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                <div className="h-3 w-full bg-muted rounded animate-pulse" />
                <div className="h-3 w-5/6 bg-muted/80 rounded animate-pulse" />
                <div className="h-3 w-2/3 bg-muted/60 rounded animate-pulse" />
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
