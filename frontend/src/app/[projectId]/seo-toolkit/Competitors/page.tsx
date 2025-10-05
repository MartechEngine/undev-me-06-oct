"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Progress } from "@/components/ui/progress";
import { Target, TrendingUp, TrendingDown, Eye, Search, BarChart3 } from "lucide-react";

const Competitors = () => {
  const [newCompetitor, setNewCompetitor] = useState("");

  const competitors = [
    {
      domain: "competitor1.com",
      name: "Digital Marketing Pro",
      sharedKeywords: 145,
      avgPosition: 8.2,
      visibility: 85,
      trend: "+12%",
      traffic: "125K"
    },
    {
      domain: "competitor2.com", 
      name: "SEO Solutions Inc",
      sharedKeywords: 98,
      avgPosition: 12.5,
      visibility: 72,
      trend: "-3%",
      traffic: "89K"
    },
    {
      domain: "competitor3.com",
      name: "Growth Marketing Co",
      sharedKeywords: 156,
      avgPosition: 6.8,
      visibility: 91,
      trend: "+8%",
      traffic: "156K"
    }
  ];

  const keywordGaps = [
    {
      keyword: "content marketing strategy",
      myPosition: null,
      competitors: [
        { domain: "competitor1.com", position: 3 },
        { domain: "competitor3.com", position: 7 }
      ],
      volume: 2400,
      difficulty: "Medium"
    },
    {
      keyword: "digital marketing automation",
      myPosition: 15,
      competitors: [
        { domain: "competitor2.com", position: 2 },
        { domain: "competitor1.com", position: 5 }
      ],
      volume: 1800,
      difficulty: "High"
    },
    {
      keyword: "seo audit checklist",
      myPosition: null,
      competitors: [
        { domain: "competitor3.com", position: 1 },
        { domain: "competitor1.com", position: 4 }
      ],
      volume: 1200,
      difficulty: "Low"
    }
  ];

  const contentGaps = [
    {
      topic: "AI in Marketing",
      myPages: 2,
      competitor: "competitor3.com",
      theirPages: 8,
      opportunity: "High"
    },
    {
      topic: "Marketing Attribution",
      myPages: 0,
      competitor: "competitor1.com", 
      theirPages: 5,
      opportunity: "Medium"
    },
    {
      topic: "Customer Journey Mapping",
      myPages: 1,
      competitor: "competitor2.com",
      theirPages: 6,
      opportunity: "High"
    }
  ];

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div>
        <PageTitle subtitle="Track and analyze your SEO competitors' performance">Competitor Analysis</PageTitle>
        <div className="mt-2 flex gap-2">
          <Button variant="outline" className="glass-button" asChild aria-label="Open Competitive Snapshot">
            <a href="../dcs-acs/competitive-snapshot">Competitive Snapshot</a>
          </Button>
          <Button variant="outline" className="glass-button" asChild aria-label="Open Rank Tracking">
            <a href="../seo-toolkit/rank-tracker">Rank Tracking</a>
          </Button>
        </div>
      </div>

      {/* Add Competitor */}
      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Target className="h-5 w-5" />
            Competitor Management
          </CardTitle>
          <CardDescription>
            Add new competitors to track and analyze their SEO performance
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex gap-4">
            <Input
              placeholder="Enter competitor domain..."
              value={newCompetitor}
              onChange={(e) => setNewCompetitor(e.target.value)}
              className="flex-1"
              aria-label="Competitor domain"
            />
            <Button className="gradient-primary" aria-label="Add competitor">
              <Target className="h-4 w-4 mr-2" />
              Add Competitor
            </Button>
          </div>
        </CardContent>
      </Card>

      <Tabs defaultValue="overview" className="space-y-6" aria-label="Competitors tabs">
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="overview" aria-label="Overview tab">Overview</TabsTrigger>
          <TabsTrigger value="keywords" aria-label="Keyword gaps tab">Keyword Gaps</TabsTrigger>
          <TabsTrigger value="content" aria-label="Content gaps tab">Content Gaps</TabsTrigger>
          <TabsTrigger value="backlinks" aria-label="Backlink gaps tab">Backlink Gaps</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-6" aria-label="Overview content">
          {/* Competitor Comparison */}
          <div className="grid grid-cols-1 gap-6">
            {competitors.length === 0 && (
              <Card className="glass-card border-white/10"><CardContent className="p-6 text-sm text-muted-foreground">No competitors yet.</CardContent></Card>
            )}
            {competitors.map((competitor, index) => (
              <Card key={index} className="glass-card border-white/10">
                <CardContent className="p-6">
                  <div className="grid grid-cols-1 md:grid-cols-6 gap-6 items-center">
                    <div className="md:col-span-2">
                      <h3 className="font-semibold text-lg">{competitor.name}</h3>
                      <p className="text-sm text-muted-foreground">{competitor.domain}</p>
                    </div>
                    
                    <div className="text-center">
                      <div className="text-2xl font-bold text-primary">{competitor.sharedKeywords}</div>
                      <div className="text-xs text-muted-foreground">Shared Keywords</div>
                    </div>
                    
                    <div className="text-center">
                      <div className="text-2xl font-bold">{competitor.avgPosition}</div>
                      <div className="text-xs text-muted-foreground">Avg Position</div>
                    </div>
                    
                    <div className="text-center">
                      <div className="text-2xl font-bold">{competitor.visibility}%</div>
                      <div className="text-xs text-muted-foreground">Visibility</div>
                      <Progress value={competitor.visibility} className="mt-1 h-1" />
                    </div>
                    
                    <div className="text-center">
                      <div className="flex items-center justify-center gap-1">
                        {competitor.trend.startsWith('+') ? 
                          <TrendingUp className="h-4 w-4 text-green-400" /> : 
                          <TrendingDown className="h-4 w-4 text-red-400" />
                        }
                        <span className={competitor.trend.startsWith('+') ? 'text-green-400' : 'text-red-400'}>
                          {competitor.trend}
                        </span>
                      </div>
                      <div className="text-xs text-muted-foreground">Est. Traffic: {competitor.traffic}</div>
                    </div>
                  </div>
                  
                  <div className="flex gap-2 mt-4">
                    <Button variant="outline" size="sm" aria-label={`View details for ${competitor.domain}`}>
                      <Eye className="h-3 w-3 mr-1" />
                      View Details
                    </Button>
                    <Button variant="outline" size="sm" aria-label={`Compare against ${competitor.domain}`}>
                      <BarChart3 className="h-3 w-3 mr-1" />
                      Compare
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>

        <TabsContent value="keywords" className="space-y-6" aria-label="Keyword gaps content">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Keyword Gap Analysis</CardTitle>
              <CardDescription>Keywords your competitors rank for but you don't</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left py-3 px-4">Keyword</th>
                      <th className="text-left py-3 px-4">My Position</th>
                      <th className="text-left py-3 px-4">Competitors</th>
                      <th className="text-left py-3 px-4">Volume</th>
                      <th className="text-left py-3 px-4">Difficulty</th>
                      <th className="text-left py-3 px-4">Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {keywordGaps.length === 0 && (
                      <tr>
                        <td colSpan={6} className="py-6 text-center text-sm text-muted-foreground">No keyword gaps found.</td>
                      </tr>
                    )}
                    {keywordGaps.map((gap, index) => (
                      <tr key={index} className="border-b border-white/5">
                        <td className="py-3 px-4 font-medium">{gap.keyword}</td>
                        <td className="py-3 px-4">
                          {gap.myPosition ? (
                            <Badge variant="outline">#{gap.myPosition}</Badge>
                          ) : (
                            <Badge variant="secondary">Not Ranking</Badge>
                          )}
                        </td>
                        <td className="py-3 px-4">
                          <div className="space-y-1">
                            {gap.competitors.map((comp, i) => (
                              <div key={i} className="flex items-center gap-2 text-sm">
                                <span className="text-muted-foreground">{comp.domain}:</span>
                                <Badge variant="outline" className="text-xs">#{comp.position}</Badge>
                              </div>
                            ))}
                          </div>
                        </td>
                        <td className="py-3 px-4">{gap.volume.toLocaleString()}</td>
                        <td className="py-3 px-4">
                          <Badge variant={
                            gap.difficulty === 'Low' ? 'secondary' :
                            gap.difficulty === 'Medium' ? 'default' : 'destructive'
                          }>
                            {gap.difficulty}
                          </Badge>
                        </td>
                        <td className="py-3 px-4">
                          <Button variant="outline" size="sm" aria-label={`Target keyword ${gap.keyword}`}>
                            Target
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="content" className="space-y-6" aria-label="Content gaps content">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Content Gap Analysis</CardTitle>
              <CardDescription>Topics where competitors have more content coverage</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {contentGaps.length === 0 && (
                  <div className="text-sm text-muted-foreground">No content gaps found.</div>
                )}
                {contentGaps.map((gap, index) => (
                  <div key={index} className="p-4 rounded-lg bg-white/5">
                    <div className="flex items-center justify-between mb-3">
                      <h3 className="font-medium">{gap.topic}</h3>
                      <Badge variant={gap.opportunity === 'High' ? 'default' : 'secondary'}>
                        {gap.opportunity} Opportunity
                      </Badge>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
                      <div>
                        <span className="text-muted-foreground">Your Content:</span>
                        <div className="font-medium">{gap.myPages} pages</div>
                      </div>
                      <div>
                        <span className="text-muted-foreground">Top Competitor:</span>
                        <div className="font-medium">{gap.competitor}</div>
                      </div>
                      <div>
                        <span className="text-muted-foreground">Their Content:</span>
                        <div className="font-medium">{gap.theirPages} pages</div>
                      </div>
                    </div>
                    <Button variant="outline" size="sm" className="mt-3" aria-label={`Research topic ${gap.topic}`}>
                      <Search className="h-3 w-3 mr-1" />
                      Research Topic
                    </Button>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="backlinks" className="space-y-6" aria-label="Backlink gaps content">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Backlink Gap Analysis</CardTitle>
              <CardDescription>Sites linking to competitors but not to you</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-12 text-muted-foreground">
                <Target className="h-12 w-12 mx-auto mb-4 opacity-50" />
                <p>Backlink gap analysis features coming soon</p>
                <p className="text-sm mt-2">Compare your backlink profile with competitors</p>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default Competitors;