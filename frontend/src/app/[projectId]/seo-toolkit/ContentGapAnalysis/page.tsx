"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Search, Plus, Download, TrendingUp, Target, FileText } from "lucide-react";

const ContentGapAnalysis = () => {
  const [competitors, setCompetitors] = useState([
    "competitor1.com",
    "competitor2.com",
    "competitor3.com"
  ]);

  const gapData = {
    uniqueToCompetitors: [
      {
        keyword: "AI marketing automation",
        volume: "8,900/mo",
        difficulty: "Medium (52)",
        competitorRanks: [2, 4, 6],
        yourRank: "Not ranking",
        opportunity: "High"
      },
      {
        keyword: "customer journey mapping",
        volume: "12,100/mo", 
        difficulty: "Medium (48)",
        competitorRanks: [1, 3, 8],
        yourRank: "Not ranking",
        opportunity: "High"
      },
      {
        keyword: "marketing attribution models",
        volume: "3,400/mo",
        difficulty: "Hard (68)",
        competitorRanks: [5, 7, 9],
        yourRank: "Not ranking", 
        opportunity: "Medium"
      }
    ],
    missingKeywords: [
      {
        keyword: "content personalization",
        volume: "6,700/mo",
        difficulty: "Medium (45)",
        competitorRanks: [3, 12, "Not ranking"],
        yourRank: "Not ranking",
        opportunity: "High"
      },
      {
        keyword: "marketing ROI calculator",
        volume: "4,200/mo",
        difficulty: "Low (32)",
        competitorRanks: [8, "Not ranking", 15],
        yourRank: "Not ranking",
        opportunity: "Very High"
      }
    ],
    weakKeywords: [
      {
        keyword: "digital marketing strategy",
        volume: "15,600/mo",
        difficulty: "High (72)",
        competitorRanks: [2, 5, 7],
        yourRank: 18,
        opportunity: "Medium"
      },
      {
        keyword: "SEO best practices",
        volume: "9,800/mo",
        difficulty: "Medium (58)",
        competitorRanks: [1, 3, 4],
        yourRank: 12,
        opportunity: "High"
      }
    ]
  };

  const getOpportunityColor = (opportunity: string) => {
    switch (opportunity) {
      case "Very High": return "bg-emerald-500/20 border-emerald-500/50 text-emerald-400";
      case "High": return "bg-green-500/20 border-green-500/50 text-green-400";
      case "Medium": return "bg-orange-500/20 border-orange-500/50 text-orange-400";
      default: return "bg-blue-500/20 border-blue-500/50 text-blue-400";
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page Header */}
      <div className="px-1">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <PageTitle subtitle="Discover keyword opportunities your competitors are capturing">Content Gap Analysis</PageTitle>
          </div>
          
          <div className="flex gap-2">
            <Button variant="outline" className="glass-button" aria-label="Export gap results">
              <Download size={16} className="mr-2" />
              Export Gaps
            </Button>
            <Button className="bg-primary hover:bg-primary/90" aria-label="Add selected to content plan">
              <Plus size={16} className="mr-2" />
              Add to Content Plan
            </Button>
          </div>
        </div>
      </div>

      {/* Analysis Setup */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Target size={20} className="text-primary" />
            Gap Analysis Setup
          </CardTitle>
          <CardDescription>Configure your domain and competitor analysis</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div>
              <label className="text-sm font-medium mb-2 block">Your Domain</label>
              <Input 
                value="app-martechengine.com" 
                disabled 
                className="glass-button bg-muted/20" 
                aria-label="Your domain"
              />
            </div>
            <div>
              <label className="text-sm font-medium mb-2 block">Competitor Domains</label>
              <div className="space-y-2">
                {competitors.map((competitor, index) => (
                  <div key={index} className="flex gap-2">
                    <Input 
                      value={competitor}
                      className="glass-button"
                      onChange={(e) => {
                        const newCompetitors = [...competitors];
                        newCompetitors[index] = e.target.value;
                        setCompetitors(newCompetitors);
                      }}
                      aria-label={`Competitor ${index + 1} domain`}
                    />
                    {index === competitors.length - 1 && competitors.length < 3 && (
                      <Button 
                        variant="outline" 
                        size="icon"
                        className="glass-button"
                        onClick={() => setCompetitors([...competitors, ""])}
                        aria-label="Add competitor"
                      >
                        <Plus size={16} />
                      </Button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
          <div className="mt-4">
            <Button className="bg-primary hover:bg-primary/90" aria-label="Find content gaps">
              <Search size={16} className="mr-2" />
              Find Content Gaps
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Gap Analysis Results */}
      <Tabs defaultValue="unique" className="space-y-4" aria-label="Content gap tabs">
        <TabsList className="glass-nav">
          <TabsTrigger value="unique" aria-label="Unique to competitors tab">Keywords Unique to Competitors</TabsTrigger>
          <TabsTrigger value="missing" aria-label="Keywords you're missing tab">Keywords You're Missing</TabsTrigger>
          <TabsTrigger value="weak" aria-label="Weak keywords tab">Weak Keywords</TabsTrigger>
        </TabsList>

        <TabsContent value="unique" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                Keywords All Competitors Rank For (But You Don't)
                <Badge variant="destructive">{gapData.uniqueToCompetitors.length} gaps found</Badge>
              </CardTitle>
              <CardDescription>
                High-opportunity keywords where all your competitors have strong positions
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left p-3 font-medium">Keyword</th>
                      <th className="text-left p-3 font-medium">Your Rank</th>
                      <th className="text-left p-3 font-medium">Competitor Ranks</th>
                      <th className="text-left p-3 font-medium">Volume</th>
                      <th className="text-left p-3 font-medium">Difficulty</th>
                      <th className="text-left p-3 font-medium">Opportunity</th>
                      <th className="text-left p-3 font-medium">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {gapData.uniqueToCompetitors.length === 0 && (
                      <tr>
                        <td colSpan={7} className="p-6 text-center text-sm text-muted-foreground">No unique competitor keywords found.</td>
                      </tr>
                    )}
                    {gapData.uniqueToCompetitors.map((item, index) => (
                      <tr key={index} className="border-b border-white/5 hover:bg-white/5">
                        <td className="p-3">
                          <div className="font-medium">{item.keyword}</div>
                        </td>
                        <td className="p-3">
                          <Badge variant="outline" className="bg-red-500/20 border-red-500/50 text-red-400">
                            {item.yourRank}
                          </Badge>
                        </td>
                        <td className="p-3">
                          <div className="flex gap-1">
                            {item.competitorRanks.map((rank, idx) => (
                              <Badge key={idx} variant="outline" className="text-xs">
                                #{rank}
                              </Badge>
                            ))}
                          </div>
                        </td>
                        <td className="p-3">
                          <span className="font-medium">{item.volume}</span>
                        </td>
                        <td className="p-3">
                          <span className="text-orange-400">{item.difficulty}</span>
                        </td>
                        <td className="p-3">
                          <Badge variant="outline" className={getOpportunityColor(item.opportunity)}>
                            {item.opportunity}
                          </Badge>
                        </td>
                        <td className="p-3">
                          <Button variant="outline" size="sm" className="glass-button" aria-label={`Add ${item.keyword} to content plan`}>
                            <FileText size={14} className="mr-1" />
                            Add to Content Plan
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

        <TabsContent value="missing" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                Keywords Some Competitors Rank For
                <Badge variant="secondary">{gapData.missingKeywords.length} opportunities</Badge>
              </CardTitle>
              <CardDescription>
                Keywords where some competitors have positions but gaps exist
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left p-3 font-medium">Keyword</th>
                      <th className="text-left p-3 font-medium">Your Rank</th>
                      <th className="text-left p-3 font-medium">Competitor Ranks</th>
                      <th className="text-left p-3 font-medium">Volume</th>
                      <th className="text-left p-3 font-medium">Difficulty</th>
                      <th className="text-left p-3 font-medium">Opportunity</th>
                      <th className="text-left p-3 font-medium">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {gapData.missingKeywords.length === 0 && (
                      <tr>
                        <td colSpan={7} className="p-6 text-center text-sm text-muted-foreground">No missing keywords.</td>
                      </tr>
                    )}
                    {gapData.missingKeywords.map((item, index) => (
                      <tr key={index} className="border-b border-white/5 hover:bg-white/5">
                        <td className="p-3">
                          <div className="font-medium">{item.keyword}</div>
                        </td>
                        <td className="p-3">
                          <Badge variant="outline" className="bg-red-500/20 border-red-500/50 text-red-400">
                            {item.yourRank}
                          </Badge>
                        </td>
                        <td className="p-3">
                          <div className="flex gap-1">
                            {item.competitorRanks.map((rank, idx) => (
                              <Badge key={idx} variant="outline" className="text-xs">
                                {typeof rank === 'number' ? `#${rank}` : rank}
                              </Badge>
                            ))}
                          </div>
                        </td>
                        <td className="p-3">
                          <span className="font-medium">{item.volume}</span>
                        </td>
                        <td className="p-3">
                          <span className="text-green-400">{item.difficulty}</span>
                        </td>
                        <td className="p-3">
                          <Badge variant="outline" className={getOpportunityColor(item.opportunity)}>
                            {item.opportunity}
                          </Badge>
                        </td>
                        <td className="p-3">
                          <Button variant="outline" size="sm" className="glass-button">
                            <FileText size={14} className="mr-1" />
                            Add to Content Plan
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

        <TabsContent value="weak" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                Keywords Where You're Underperforming
                <Badge variant="outline" className="bg-orange-500/20 border-orange-500/50 text-orange-400">
                  {gapData.weakKeywords.length} to improve
                </Badge>
              </CardTitle>
              <CardDescription>
                Keywords where your ranking is significantly lower than competitors
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left p-3 font-medium">Keyword</th>
                      <th className="text-left p-3 font-medium">Your Rank</th>
                      <th className="text-left p-3 font-medium">Competitor Ranks</th>
                      <th className="text-left p-3 font-medium">Volume</th>
                      <th className="text-left p-3 font-medium">Difficulty</th>
                      <th className="text-left p-3 font-medium">Opportunity</th>
                      <th className="text-left p-3 font-medium">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {gapData.weakKeywords.length === 0 && (
                      <tr>
                        <td colSpan={7} className="p-6 text-center text-sm text-muted-foreground">No weak keywords.</td>
                      </tr>
                    )}
                    {gapData.weakKeywords.map((item, index) => (
                      <tr key={index} className="border-b border-white/5 hover:bg-white/5">
                        <td className="p-3">
                          <div className="font-medium">{item.keyword}</div>
                        </td>
                        <td className="p-3">
                          <Badge variant="outline" className="bg-orange-500/20 border-orange-500/50 text-orange-400">
                            #{item.yourRank}
                          </Badge>
                        </td>
                        <td className="p-3">
                          <div className="flex gap-1">
                            {item.competitorRanks.map((rank, idx) => (
                              <Badge key={idx} variant="outline" className="text-xs">
                                #{rank}
                              </Badge>
                            ))}
                          </div>
                        </td>
                        <td className="p-3">
                          <span className="font-medium">{item.volume}</span>
                        </td>
                        <td className="p-3">
                          <span className="text-red-400">{item.difficulty}</span>
                        </td>
                        <td className="p-3">
                          <Badge variant="outline" className={getOpportunityColor(item.opportunity)}>
                            {item.opportunity}
                          </Badge>
                        </td>
                        <td className="p-3">
                          <Button variant="outline" size="sm" className="glass-button" aria-label={`Optimize content for ${item.keyword}`}>
                            <TrendingUp size={14} className="mr-1" />
                            Optimize Content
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
      </Tabs>
    </div>
  );
};

export default ContentGapAnalysis;