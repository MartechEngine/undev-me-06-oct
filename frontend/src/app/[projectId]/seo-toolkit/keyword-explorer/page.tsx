"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Progress } from "@/components/ui/progress";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { 
  Search,
  TrendingUp,
  Target,
  BarChart3,
  Lightbulb,
  ArrowUpRight,
  ArrowDownRight,
  Minus,
  Users,
  DollarSign
} from "lucide-react";

const KeywordExplorer = () => {
  const [searchQuery, setSearchQuery] = useState("");
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  const mockKeywordData = [
    {
      keyword: "seo tools",
      volume: 12000,
      difficulty: 65,
      cpc: 3.20,
      intent: "Commercial",
      trend: "up",
      trendValue: 15,
      serpFeatures: ["Featured Snippet", "People Also Ask", "Video"]
    },
    {
      keyword: "keyword research tool",
      volume: 8500,
      difficulty: 70,
      cpc: 4.15,
      intent: "Commercial",
      trend: "up",
      trendValue: 8,
      serpFeatures: ["Featured Snippet", "Reviews"]
    },
    {
      keyword: "best seo software",
      volume: 6200,
      difficulty: 75,
      cpc: 5.80,
      intent: "Commercial",
      trend: "stable",
      trendValue: 0,
      serpFeatures: ["Reviews", "Shopping"]
    },
    {
      keyword: "seo analysis",
      volume: 4300,
      difficulty: 45,
      cpc: 2.10,
      intent: "Informational",
      trend: "down",
      trendValue: -5,
      serpFeatures: ["People Also Ask", "Image Pack"]
    }
  ];

  const getDifficultyColor = (difficulty: number) => {
    if (difficulty >= 70) return "bg-red-500/20 border-red-500/50 text-red-400";
    if (difficulty >= 50) return "bg-yellow-500/20 border-yellow-500/50 text-yellow-400";
    return "bg-emerald-500/20 border-emerald-500/50 text-emerald-400";
  };

  const getTrendIcon = (trend: string) => {
    switch (trend) {
      case "up":
        return <ArrowUpRight size={14} className="text-emerald-400" />;
      case "down":
        return <ArrowDownRight size={14} className="text-red-400" />;
      default:
        return <Minus size={14} className="text-gray-400" />;
    }
  };

  const handleAnalyze = () => {
    if (!searchQuery.trim()) return;
    
    setIsAnalyzing(true);
    setTimeout(() => {
      setIsAnalyzing(false);
    }, 2000);
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex items-center gap-3">
        <Search className="h-8 w-8 text-primary" />
        <div>
          <PageTitle subtitle="Analyze keywords for volume, difficulty, intent, and SERP features">Keyword Explorer</PageTitle>
        </div>
      </div>

      {/* Search Interface */}
      <Card>
        <CardHeader>
          <CardTitle>Keyword Analysis</CardTitle>
          <CardDescription>
            Enter a keyword or phrase to analyze its metrics and potential
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex gap-4">
            <div className="flex-1">
              <Label htmlFor="keyword-input">Keyword or Phrase</Label>
              <Input
                id="keyword-input"
                placeholder="e.g., 'best seo tools'"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="glass-button"
                onKeyPress={(e) => e.key === 'Enter' && handleAnalyze()}
                aria-label="Enter keyword or phrase"
              />
            </div>
            <div className="flex items-end">
              <Button 
                onClick={handleAnalyze}
                disabled={!searchQuery.trim() || isAnalyzing}
                className="btn-primary"
                aria-label="Analyze keyword"
              >
                {isAnalyzing ? "Analyzing..." : "Analyze"}
              </Button>
            </div>
          </div>
          
          {isAnalyzing && (
            <div className="space-y-2">
              <div className="flex justify-between text-sm">
                <span>Analyzing keyword metrics...</span>
                <span>Fetching SERP data...</span>
              </div>
              <Progress value={65} className="h-2" />
            </div>
          )}
        </CardContent>
      </Card>

      {/* Results */}
      <Tabs defaultValue="overview" className="space-y-4" aria-label="Keyword explorer result sections">
        <TabsList className="glass-nav">
          <TabsTrigger value="overview" aria-label="Overview tab">Overview</TabsTrigger>
          <TabsTrigger value="related" aria-label="Related keywords tab">Related Keywords</TabsTrigger>
          <TabsTrigger value="serp" aria-label="SERP analysis tab">SERP Analysis</TabsTrigger>
          <TabsTrigger value="trends" aria-label="Trends tab">Trends</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-6">
          {/* Key Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div className="space-y-1">
                    <p className="text-sm text-muted-foreground">Search Volume</p>
                    <p className="text-2xl font-bold">12,000</p>
                    <p className="text-xs text-muted-foreground">monthly searches</p>
                  </div>
                  <div className="w-12 h-12 rounded-xl bg-primary/20 flex items-center justify-center">
                    <BarChart3 className="h-6 w-6 text-primary" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div className="space-y-1">
                    <p className="text-sm text-muted-foreground">Difficulty</p>
                    <p className="text-2xl font-bold">65/100</p>
                    <p className="text-xs text-muted-foreground">competition score</p>
                  </div>
                  <div className="w-12 h-12 rounded-xl bg-yellow-500/20 flex items-center justify-center">
                    <Target className="h-6 w-6 text-yellow-400" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div className="space-y-1">
                    <p className="text-sm text-muted-foreground">CPC</p>
                    <p className="text-2xl font-bold">$3.20</p>
                    <p className="text-xs text-muted-foreground">cost per click</p>
                  </div>
                  <div className="w-12 h-12 rounded-xl bg-emerald-500/20 flex items-center justify-center">
                    <DollarSign className="h-6 w-6 text-emerald-400" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card">
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div className="space-y-1">
                    <p className="text-sm text-muted-foreground">Intent</p>
                    <p className="text-lg font-bold">Commercial</p>
                    <p className="text-xs text-muted-foreground">search intent</p>
                  </div>
                  <div className="w-12 h-12 rounded-xl bg-cyan-500/20 flex items-center justify-center">
                    <Users className="h-6 w-6 text-cyan-400" />
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Related Keywords Table */}
          <Card>
            <CardHeader>
              <CardTitle>Related Keywords & Variations</CardTitle>
              <CardDescription>
                Discover similar keywords and their metrics
              </CardDescription>
            </CardHeader>
            <CardContent>
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Keyword</TableHead>
                    <TableHead>Volume</TableHead>
                    <TableHead>Difficulty</TableHead>
                    <TableHead>CPC</TableHead>
                    <TableHead>Intent</TableHead>
                    <TableHead>Trend</TableHead>
                    <TableHead>SERP Features</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {isAnalyzing && (
                    <TableRow>
                      <TableCell colSpan={7} className="p-4">
                        <div className="space-y-2" role="status" aria-label="Loading keyword results">
                          {Array.from({ length: 4 }).map((_, i) => (
                            <div key={i} className="h-8 w-full bg-muted rounded animate-pulse" />
                          ))}
                        </div>
                      </TableCell>
                    </TableRow>
                  )}
                  {!isAnalyzing && mockKeywordData.length === 0 && (
                    <TableRow>
                      <TableCell colSpan={7} className="p-6 text-center text-sm text-muted-foreground">
                        No keyword data. Try a different seed.
                      </TableCell>
                    </TableRow>
                  )}
                  {mockKeywordData.map((item, index) => (
                    <TableRow key={index}>
                      <TableCell className="font-medium">{item.keyword}</TableCell>
                      <TableCell>{item.volume.toLocaleString()}</TableCell>
                      <TableCell>
                        <Badge className={getDifficultyColor(item.difficulty)}>
                          {item.difficulty}
                        </Badge>
                      </TableCell>
                      <TableCell>${item.cpc}</TableCell>
                      <TableCell>
                        <Badge variant="outline">{item.intent}</Badge>
                      </TableCell>
                      <TableCell>
                        <div className="flex items-center gap-1">
                          {getTrendIcon(item.trend)}
                          <span className="text-sm">{item.trendValue}%</span>
                        </div>
                      </TableCell>
                      <TableCell>
                        <div className="flex flex-wrap gap-1">
                          {item.serpFeatures.slice(0, 2).map((feature, i) => (
                            <Badge key={i} variant="secondary" className="text-xs">
                              {feature}
                            </Badge>
                          ))}
                          {item.serpFeatures.length > 2 && (
                            <Badge variant="secondary" className="text-xs">
                              +{item.serpFeatures.length - 2}
                            </Badge>
                          )}
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="related" className="space-y-6">
          <Card className="glass-card">
            <CardHeader>
              <CardTitle>Keyword Suggestions</CardTitle>
              <CardDescription>
                AI-powered keyword suggestions based on your input
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {["seo analytics", "website optimization", "search ranking", "digital marketing tools", "content optimization", "link building tools"].map((suggestion, index) => (
                    <div key={index} className="glass-button p-4 rounded-lg">
                      <div className="flex items-center justify-between">
                        <span className="font-medium">{suggestion}</span>
                        <Button variant="ghost" size="sm" aria-label={`Use suggestion ${suggestion}`}>
                          <Lightbulb size={14} />
                        </Button>
                      </div>
                      <div className="flex gap-4 mt-2 text-sm text-muted-foreground">
                        <span>Vol: 5.2K</span>
                        <span>Diff: 45</span>
                        <span>CPC: $2.80</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="serp" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>SERP Features Analysis</CardTitle>
              <CardDescription>
                Understanding the search results landscape for this keyword
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  <div className="glass-button p-4 rounded-lg">
                    <h4 className="font-medium mb-2">Featured Snippet</h4>
                    <p className="text-sm text-muted-foreground">Present in 78% of results</p>
                    <Badge className="bg-emerald-500/20 text-emerald-400 mt-2">High Opportunity</Badge>
                  </div>
                  <div className="glass-button p-4 rounded-lg">
                    <h4 className="font-medium mb-2">People Also Ask</h4>
                    <p className="text-sm text-muted-foreground">Present in 92% of results</p>
                    <Badge className="bg-yellow-500/20 text-yellow-400 mt-2">Medium Opportunity</Badge>
                  </div>
                  <div className="glass-button p-4 rounded-lg">
                    <h4 className="font-medium mb-2">Video Results</h4>
                    <p className="text-sm text-muted-foreground">Present in 45% of results</p>
                    <Badge className="bg-cyan-500/20 text-cyan-400 mt-2">Video Content Gap</Badge>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="trends" className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle>Search Trends</CardTitle>
              <CardDescription>
                Historical search volume and trend analysis
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64 flex items-center justify-center glass-button rounded-lg">
                <div className="text-center">
                  <TrendingUp className="h-16 w-16 text-muted-foreground mx-auto mb-4" />
                  <p className="text-muted-foreground">Trend chart would be displayed here</p>
                  <p className="text-sm text-muted-foreground mt-2">
                    Integration with Google Trends API coming soon
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default KeywordExplorer;