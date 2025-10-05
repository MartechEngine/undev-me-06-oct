"use client";

import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Calendar, TrendingDown, RefreshCw, Clock, AlertTriangle, CheckCircle, Search, Filter } from "lucide-react";
import PageTitle from "@/components/common/PageTitle";

const ContentFreshness = () => {
  const [selectedTab, setSelectedTab] = useState("heatmap");
  const [refreshQueue, setRefreshQueue] = useState<number[]>([]);

  // Sample content data with age and performance
  const contentData = [
    {
      id: 1,
      title: "Complete Guide to SEO in 2023",
      url: "/blog/seo-guide-2023",
      publishDate: "2023-01-15",
      lastUpdate: "2023-06-20",
      ageInDays: 320,
      traffic: { current: 2847, trend: "down", change: -23 },
      rankings: { current: 12, previous: 8, change: -4 },
      priority: "high",
      status: "declining"
    },
    {
      id: 2,
      title: "Best SEO Tools for Small Business",
      url: "/blog/best-seo-tools",
      publishDate: "2023-03-10",
      lastUpdate: "2023-08-15",
      ageInDays: 265,
      traffic: { current: 1234, trend: "stable", change: 0 },
      rankings: { current: 6, previous: 6, change: 0 },
      priority: "medium",
      status: "stable"
    },
    {
      id: 3,
      title: "Link Building Strategies That Work",
      url: "/blog/link-building-strategies",
      publishDate: "2022-11-20",
      lastUpdate: "2023-02-10",
      ageInDays: 398,
      traffic: { current: 892, trend: "down", change: -45 },
      rankings: { current: 18, previous: 12, change: -6 },
      priority: "critical",
      status: "critical"
    },
    {
      id: 4,
      title: "Content Marketing ROI Calculator",
      url: "/tools/content-roi-calculator",
      publishDate: "2023-07-01",
      lastUpdate: "2023-11-01",
      ageInDays: 152,
      traffic: { current: 3421, trend: "up", change: 12 },
      rankings: { current: 4, previous: 7, change: 3 },
      priority: "low",
      status: "fresh"
    },
    {
      id: 5,
      title: "Keyword Research Tutorial",
      url: "/blog/keyword-research-tutorial",
      publishDate: "2023-02-28",
      lastUpdate: "2023-09-12",
      ageInDays: 287,
      traffic: { current: 1567, trend: "down", change: -15 },
      rankings: { current: 9, previous: 7, change: -2 },
      priority: "medium",
      status: "declining"
    }
  ];

  const getStatusColor = (status: string) => {
    switch (status) {
      case "critical": return "bg-red-500/10 border-red-500/30 text-red-400";
      case "declining": return "bg-orange-500/10 border-orange-500/30 text-orange-400";
      case "stable": return "bg-yellow-500/10 border-yellow-500/30 text-yellow-400";
      case "fresh": return "bg-green-500/10 border-green-500/30 text-green-400";
      default: return "bg-gray-500/10 border-gray-500/30 text-gray-400";
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case "critical": return "bg-red-500/20 text-red-400";
      case "high": return "bg-orange-500/20 text-orange-400";
      case "medium": return "bg-yellow-500/20 text-yellow-400";
      case "low": return "bg-green-500/20 text-green-400";
      default: return "bg-gray-500/20 text-gray-400";
    }
  };

  const toggleRefreshQueue = (id: number) => {
    setRefreshQueue(prev => 
      prev.includes(id) 
        ? prev.filter(itemId => itemId !== id)
        : [...prev, id]
    );
  };

  const ContentHeatmap = () => (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
      {contentData.map((content) => {
        const ageScore = Math.max(0, 100 - (content.ageInDays / 365) * 100);
        const performanceScore = content.traffic.current > 2000 ? 
          (content.traffic.change >= 0 ? 100 : 75) : 
          (content.traffic.change >= 0 ? 60 : 30);
        
        const overallScore = (ageScore + performanceScore) / 2;
        
        let bgColor = "bg-green-500/20 border-green-500/30";
        if (overallScore < 30) bgColor = "bg-red-500/20 border-red-500/30";
        else if (overallScore < 60) bgColor = "bg-orange-500/20 border-orange-500/30";
        else if (overallScore < 80) bgColor = "bg-yellow-500/20 border-yellow-500/30";

        return (
          <Card key={content.id} className={`glass-card ${bgColor} cursor-pointer hover:scale-105 transition-all`}>
            <CardHeader className="pb-2">
              <CardTitle className="text-sm line-clamp-2">{content.title}</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2 text-xs">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Age:</span>
                  <span>{content.ageInDays} days</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Traffic:</span>
                  <span className={content.traffic.trend === "up" ? "text-green-400" : 
                                 content.traffic.trend === "down" ? "text-red-400" : "text-yellow-400"}>
                    {content.traffic.current}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Rank:</span>
                  <span>#{content.rankings.current}</span>
                </div>
                <Badge variant="outline" className={getStatusColor(content.status)}>
                  {content.status}
                </Badge>
              </div>
            </CardContent>
          </Card>
        );
      })}
    </div>
  );

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex justify-between items-start">
        <div>
          <PageTitle subtitle="Monitor content age and performance to identify refresh opportunities">
            Content Freshness Tracker
          </PageTitle>
          {/* <h1 className="text-3xl font-bold bg-gradient-to-r from-primary to-purple-400 bg-clip-text text-transparent">
            Content Freshness Tracker
          </h1>
          <p className="text-muted-foreground mt-2">
            Monitor content age and performance to identify refresh opportunities
          </p> */}
        </div>
        <div className="flex gap-3">
          <Button variant="outline" className="glass-button">
            <Calendar className="h-4 w-4 mr-2" />
            Schedule Refresh
          </Button>
          <Button 
            disabled={refreshQueue.length === 0}
          >
            <RefreshCw className="h-4 w-4 mr-2" />
            Refresh Selected ({refreshQueue.length})
          </Button>
        </div>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="glass-card border-white/10">
          <CardHeader className="pb-2">
            <CardDescription>Content Needing Refresh</CardDescription>
            <CardTitle className="text-2xl font-bold text-orange-400">12</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">Pages showing decline</p>
          </CardContent>
        </Card>

        <Card className="glass-card border-white/10">
          <CardHeader className="pb-2">
            <CardDescription>Average Content Age</CardDescription>
            <CardTitle className="text-2xl font-bold text-primary">284</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">Days since last update</p>
          </CardContent>
        </Card>

        <Card className="glass-card border-white/10">
          <CardHeader className="pb-2">
            <CardDescription>Declining Traffic</CardDescription>
            <CardTitle className="text-2xl font-bold text-red-400">-23%</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">Avg. traffic change</p>
          </CardContent>
        </Card>

        <Card className="glass-card border-white/10">
          <CardHeader className="pb-2">
            <CardDescription>Refreshed This Month</CardDescription>
            <CardTitle className="text-2xl font-bold text-green-400">8</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">Recently updated</p>
          </CardContent>
        </Card>
      </div>

      {/* Main Content */}
      <Tabs value={selectedTab} onValueChange={setSelectedTab}>
        <div className="flex items-center justify-between">
          <TabsList className="glass-nav">
            <TabsTrigger value="heatmap">Freshness Heatmap</TabsTrigger>
            <TabsTrigger value="queue">Refresh Queue</TabsTrigger>
            <TabsTrigger value="history">Refresh History</TabsTrigger>
          </TabsList>
          
          <div className="flex gap-2">
            <Select defaultValue="all">
              <SelectTrigger className="w-[150px] glass-button">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Content</SelectItem>
                <SelectItem value="critical">Critical Only</SelectItem>
                <SelectItem value="declining">Declining</SelectItem>
                <SelectItem value="stable">Stable</SelectItem>
              </SelectContent>
            </Select>
            
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
              <Input 
                placeholder="Search content..." 
                className="pl-10 w-[200px] glass-button"
              />
            </div>
          </div>
        </div>

        <TabsContent value="heatmap" className="space-y-4">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Content Age vs Performance Matrix</CardTitle>
              <CardDescription>
                Red = Needs immediate refresh, Orange = Monitor closely, Yellow = Schedule refresh, Green = Performing well
              </CardDescription>
            </CardHeader>
            <CardContent>
              <ContentHeatmap />
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="queue" className="space-y-4">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Refresh Priority Queue</CardTitle>
              <CardDescription>Content prioritized for refresh based on performance decline</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {contentData
                  .sort((a, b) => {
                    const priorityOrder = { critical: 4, high: 3, medium: 2, low: 1 };
                    return priorityOrder[b.priority as keyof typeof priorityOrder] - priorityOrder[a.priority as keyof typeof priorityOrder];
                  })
                  .map((content) => (
                    <div key={content.id} className="flex items-center justify-between p-4 rounded-lg glass-button hover:bg-white/5 transition-all">
                      <div className="flex items-center gap-4">
                        <input 
                          type="checkbox"
                          checked={refreshQueue.includes(content.id)}
                          onChange={() => toggleRefreshQueue(content.id)}
                          className="w-4 h-4 text-primary bg-transparent border-white/20 rounded focus:ring-primary focus:ring-2"
                        />
                        <div className="flex-1">
                          <h4 className="font-medium">{content.title}</h4>
                          <div className="flex items-center gap-4 mt-1">
                            <Badge variant="outline" className={getPriorityColor(content.priority)}>
                              {content.priority} priority
                            </Badge>
                            <span className="text-sm text-muted-foreground">
                              {content.ageInDays} days old
                            </span>
                            <span className={`text-sm ${content.traffic.trend === "down" ? "text-red-400" : "text-green-400"}`}>
                              Traffic: {content.traffic.change > 0 ? "+" : ""}{content.traffic.change}%
                            </span>
                          </div>
                        </div>
                      </div>
                      <div className="flex gap-2">
                        <Button size="sm" variant="outline" className="glass-button">
                          Quick Refresh
                        </Button>
                        <Button size="sm" variant="outline" className="glass-button">
                          Full Rewrite
                        </Button>
                      </div>
                    </div>
                  ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="history" className="space-y-4">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Refresh History</CardTitle>
              <CardDescription>Track performance improvements after content refreshes</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div className="flex items-center justify-between p-4 rounded-lg glass-button">
                  <div>
                    <h4 className="font-medium">SEO Best Practices Guide</h4>
                    <div className="flex items-center gap-4 mt-1 text-sm text-muted-foreground">
                      <span>Refreshed: Nov 15, 2024</span>
                      <span className="text-green-400">Traffic: +45%</span>
                      <span className="text-green-400">Rankings: +8 positions</span>
                    </div>
                  </div>
                  <Badge variant="outline" className="border-green-500/50 text-green-400">
                    Success
                  </Badge>
                </div>
                
                <div className="flex items-center justify-between p-4 rounded-lg glass-button">
                  <div>
                    <h4 className="font-medium">Link Building Strategies</h4>
                    <div className="flex items-center gap-4 mt-1 text-sm text-muted-foreground">
                      <span>Refreshed: Nov 10, 2024</span>
                      <span className="text-green-400">Traffic: +23%</span>
                      <span className="text-green-400">Rankings: +5 positions</span>
                    </div>
                  </div>
                  <Badge variant="outline" className="border-green-500/50 text-green-400">
                    Success
                  </Badge>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default ContentFreshness;