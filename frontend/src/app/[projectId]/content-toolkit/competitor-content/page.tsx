"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Target, TrendingUp, Eye, ExternalLink, Search, Filter, BarChart3, FileText, Calendar, Users } from "lucide-react";

const CompetitorContent = () => {
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedCompetitor, setSelectedCompetitor] = useState("competitor1");

  const mockCompetitors = [
    { id: "competitor1", name: "Competitor A", domain: "competitor-a.com", contentScore: 85 },
    { id: "competitor2", name: "Competitor B", domain: "competitor-b.com", contentScore: 78 },
    { id: "competitor3", name: "Competitor C", domain: "competitor-c.com", contentScore: 72 }
  ];

  const mockContentAnalysis = [
    {
      title: "Ultimate SEO Guide 2024",
      url: "/seo-guide-2024",
      competitor: "Competitor A",
      wordCount: 4250,
      traffic: 15000,
      keywords: 45,
      backlinks: 128,
      contentGaps: ["AI optimization", "voice search"],
      publishedDate: "2024-01-15"
    },
    {
      title: "Content Marketing Mastery",
      url: "/content-marketing-guide", 
      competitor: "Competitor B",
      wordCount: 3800,
      traffic: 12000,
      keywords: 38,
      backlinks: 95,
      contentGaps: ["video content", "interactive elements"],
      publishedDate: "2024-01-10"
    }
  ];

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div>
        <PageTitle subtitle="Analyze competitor content strategies and identify opportunities">
          Competitor Content Analysis
        </PageTitle>
      </div>

      <Tabs defaultValue="analysis" className="space-y-6">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="analysis">Content Analysis</TabsTrigger>
          <TabsTrigger value="gaps">Content Gaps</TabsTrigger>
          <TabsTrigger value="opportunities">Opportunities</TabsTrigger>
        </TabsList>

        <TabsContent value="analysis" className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {mockCompetitors.map((comp) => (
              <Card key={comp.id} className="glass-card border-white/10">
                <CardHeader>
                  <CardTitle className="text-lg">{comp.name}</CardTitle>
                  <CardDescription>{comp.domain}</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="text-center">
                    <div className="text-2xl font-bold text-primary">{comp.contentScore}</div>
                    <p className="text-xs text-muted-foreground">Content Score</p>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Top Performing Content</CardTitle>
              <CardDescription>Competitor content analysis with performance insights</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {mockContentAnalysis.map((content, index) => (
                  <div key={index} className="p-4 border rounded-lg">
                    <div className="flex items-start justify-between mb-3">
                      <div>
                        <h3 className="font-medium">{content.title}</h3>
                        <p className="text-sm text-muted-foreground">{content.competitor} • {content.url}</p>
                      </div>
                      <Badge variant="outline">{content.publishedDate}</Badge>
                    </div>

                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-3">
                      <div className="text-center">
                        <FileText className="h-4 w-4 mx-auto mb-1 text-blue-400" />
                        <div className="text-sm font-medium">{content.wordCount.toLocaleString()}</div>
                        <div className="text-xs text-muted-foreground">Words</div>
                      </div>
                      <div className="text-center">
                        <TrendingUp className="h-4 w-4 mx-auto mb-1 text-green-400" />
                        <div className="text-sm font-medium">{content.traffic.toLocaleString()}</div>
                        <div className="text-xs text-muted-foreground">Traffic</div>
                      </div>
                      <div className="text-center">
                        <Target className="h-4 w-4 mx-auto mb-1 text-purple-400" />
                        <div className="text-sm font-medium">{content.keywords}</div>
                        <div className="text-xs text-muted-foreground">Keywords</div>
                      </div>
                      <div className="text-center">
                        <ExternalLink className="h-4 w-4 mx-auto mb-1 text-orange-400" />
                        <div className="text-sm font-medium">{content.backlinks}</div>
                        <div className="text-xs text-muted-foreground">Backlinks</div>
                      </div>
                    </div>

                    <div className="flex items-center justify-between">
                      <div className="flex gap-1">
                        {content.contentGaps.map((gap, gapIndex) => (
                          <Badge key={gapIndex} variant="secondary" className="text-xs">
                            Gap: {gap}
                          </Badge>
                        ))}
                      </div>
                      <Button size="sm" variant="outline">
                        <Eye className="h-4 w-4 mr-1" />
                        Analyze
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="gaps" className="space-y-6">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Content Gap Opportunities</CardTitle>
              <CardDescription>Topics your competitors cover that you don't</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="p-4 border border-green-500/20 bg-green-500/5 rounded-lg">
                  <h3 className="font-medium text-green-400">High Opportunity: AI-Powered SEO Tools</h3>
                  <p className="text-sm text-muted-foreground mt-1">
                    3 competitors have comprehensive guides on AI SEO tools with 25K+ monthly traffic
                  </p>
                  <Button size="sm" className="mt-2">Create Content Brief</Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="opportunities" className="space-y-6">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Content Opportunities</CardTitle>
              <CardDescription>AI-identified opportunities to outperform competitors</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="p-4 border rounded-lg">
                  <h3 className="font-medium">Outrank "SEO Best Practices 2024"</h3>
                  <p className="text-sm text-muted-foreground">
                    Competitor's top article has 5K words, 89% content score. You can improve with better structure and AI optimization.
                  </p>
                  <Button size="sm" variant="outline" className="mt-2">Generate Competitive Brief</Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default CompetitorContent;