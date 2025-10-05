"use client";

import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Brain, Plus, Search, FileText, TrendingUp, Target, Zap } from "lucide-react";

const TopicIdeas = () => {
  const [seedKeyword, setSeedKeyword] = useState("");
  
  const topicClusters = [
    {
      id: 1,
      pillarTopic: "AI Marketing Strategy",
      description: "Comprehensive guide to implementing AI in marketing workflows",
      difficulty: "Medium",
      opportunity: "High",
      estimatedTraffic: "15,000-25,000",
      subTopics: [
        {
          title: "How to use AI for content creation",
          volume: "8,900/mo",
          difficulty: "Low (32)",
          type: "How-to Guide"
        },
        {
          title: "Best AI analytics tools for marketers",
          volume: "4,200/mo", 
          difficulty: "Medium (45)",
          type: "Tool Comparison"
        },
        {
          title: "AI marketing automation strategies",
          volume: "6,700/mo",
          difficulty: "Medium (52)",
          type: "Strategy Guide"
        },
        {
          title: "Marketing AI implementation checklist",
          volume: "2,100/mo",
          difficulty: "Low (28)",
          type: "Resource"
        }
      ]
    },
    {
      id: 2,
      pillarTopic: "Content Marketing Optimization",
      description: "Advanced strategies for maximizing content performance and ROI",
      difficulty: "Low",
      opportunity: "Very High",
      estimatedTraffic: "20,000-35,000",
      subTopics: [
        {
          title: "Content performance metrics that matter",
          volume: "5,400/mo",
          difficulty: "Low (35)",
          type: "Analytics Guide"
        },
        {
          title: "How to repurpose content across channels",
          volume: "3,800/mo",
          difficulty: "Low (29)",
          type: "How-to Guide"
        },
        {
          title: "Content optimization for voice search",
          volume: "7,200/mo",
          difficulty: "Medium (48)",
          type: "Optimization Guide"
        },
        {
          title: "Building a content calendar that works",
          volume: "9,100/mo",
          difficulty: "Low (33)",
          type: "Planning Guide"
        }
      ]
    },
    {
      id: 3,
      pillarTopic: "Technical SEO Mastery",
      description: "Deep dive into technical aspects of SEO for better performance",
      difficulty: "High",
      opportunity: "Medium",
      estimatedTraffic: "10,000-18,000",
      subTopics: [
        {
          title: "Core Web Vitals optimization guide",
          volume: "6,300/mo",
          difficulty: "Medium (55)",
          type: "Technical Guide"
        },
        {
          title: "JavaScript SEO best practices",
          volume: "3,400/mo",
          difficulty: "Hard (68)",
          type: "Technical Guide"
        },
        {
          title: "Schema markup implementation",
          volume: "4,800/mo",
          difficulty: "Medium (58)",
          type: "Implementation Guide"
        },
        {
          title: "International SEO strategy",
          volume: "2,900/mo",
          difficulty: "Hard (72)",
          type: "Strategy Guide"
        }
      ]
    }
  ];

  const trendingTopics = [
    {
      title: "AI-powered customer segmentation",
      trend: "+145%",
      volume: "12,400/mo",
      reason: "Rising interest in personalization"
    },
    {
      title: "Zero-click search optimization",
      trend: "+89%", 
      volume: "8,700/mo",
      reason: "Growing featured snippet importance"
    },
    {
      title: "Sustainable marketing practices",
      trend: "+67%",
      volume: "5,200/mo",
      reason: "Increased ESG focus"
    },
    {
      title: "Voice commerce strategies",
      trend: "+234%",
      volume: "3,800/mo",
      reason: "Smart speaker adoption surge"
    }
  ];

  const getDifficultyColor = (difficulty: string) => {
    switch (difficulty) {
      case "High": return "text-red-400";
      case "Medium": return "text-orange-400";
      case "Low": return "text-green-400";
      default: return "text-muted-foreground";
    }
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
            <h1 className="text-3xl font-bold text-primary">Topic Ideas Generator</h1>
            <p className="text-muted-foreground">
              AI-powered topical clustering and content ideation for strategic planning
            </p>
          </div>
          
          <div className="flex gap-2">
            <Button variant="outline" className="glass-button">
              <FileText size={16} className="mr-2" />
              Export Topics
            </Button>
            <Button className="bg-primary hover:bg-primary/90">
              <Brain size={16} className="mr-2" />
              Generate New Cluster
            </Button>
          </div>
        </div>
      </div>

      {/* Topic Cluster Generator */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Brain size={20} className="text-primary" />
            AI Topical Clusterer
          </CardTitle>
          <CardDescription>
            Enter a seed keyword to generate comprehensive topic clusters with sub-topics
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex gap-4 mb-6">
            <Input
              placeholder="Enter seed keyword (e.g., 'AI in marketing')"
              value={seedKeyword}
              onChange={(e) => setSeedKeyword(e.target.value)}
              className="glass-button flex-1"
              aria-label="Seed keyword"
            />
            <Button 
              disabled={!seedKeyword.trim()}
              aria-label="Generate topic clusters"
            >
              <Zap size={16} className="mr-2" />
              Generate Clusters
            </Button>
          </div>
          
          <div className="text-sm text-muted-foreground">
            💡 <strong>Pro Tip:</strong> Use broad industry terms for best results (e.g., "digital marketing", "customer experience", "data analytics")
          </div>
        </CardContent>
      </Card>

      {/* Topic Clusters */}
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <h2 className="text-2xl font-bold">Generated Topic Clusters</h2>
          <Badge variant="outline" className="bg-primary/20 border-primary/50 text-primary">
            {topicClusters.length} clusters generated
          </Badge>
        </div>

        {topicClusters.length === 0 && (
          <Card className="glass-card">
            <CardContent className="p-6 text-sm text-muted-foreground">No topic clusters yet. Enter a seed and generate.</CardContent>
          </Card>
        )}
        {topicClusters.map((cluster) => (
          <Card key={cluster.id} className="glass-card">
            <CardHeader>
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <CardTitle className="text-xl mb-2 flex items-center gap-2">
                    <Target size={20} className="text-primary" />
                    {cluster.pillarTopic}
                  </CardTitle>
                  <CardDescription className="text-base mb-4">
                    {cluster.description}
                  </CardDescription>
                  <div className="flex items-center gap-4">
                    <div className="flex items-center gap-2">
                      <span className="text-sm text-muted-foreground">Difficulty:</span>
                      <span className={`font-medium ${getDifficultyColor(cluster.difficulty)}`}>
                        {cluster.difficulty}
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm text-muted-foreground">Opportunity:</span>
                      <Badge variant="outline" className={getOpportunityColor(cluster.opportunity)}>
                        {cluster.opportunity}
                      </Badge>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="text-sm text-muted-foreground">Est. Traffic:</span>
                      <span className="font-medium">{cluster.estimatedTraffic}</span>
                    </div>
                  </div>
                </div>
                <div className="flex gap-2">
                  <Button variant="outline" className="glass-button" aria-label={`Add cluster ${cluster.pillarTopic} to content plan`}>
                    <Plus size={16} className="mr-2" />
                    Add to Content Plan
                  </Button>
                  <Button variant="outline" className="glass-button" aria-label={`Create brief for ${cluster.pillarTopic}`}>
                    <FileText size={16} className="mr-2" />
                    Create Brief
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-3">
                <h4 className="font-semibold text-sm text-muted-foreground mb-3">SUPPORTING SUB-TOPICS</h4>
                {cluster.subTopics.map((subTopic, index) => (
                  <div 
                    key={index}
                    className="flex items-center justify-between p-3 rounded-lg glass-button hover:bg-white/5 transition-colors"
                  >
                    <div className="flex-1">
                      <h5 className="font-medium">{subTopic.title}</h5>
                      <div className="flex items-center gap-4 mt-1 text-sm text-muted-foreground">
                        <span>{subTopic.volume}</span>
                        <span className={getDifficultyColor(subTopic.difficulty.split(' ')[0])}>
                          {subTopic.difficulty}
                        </span>
                        <Badge variant="outline" className="text-xs">
                          {subTopic.type}
                        </Badge>
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <Button variant="ghost" size="sm" className="glass-button" aria-label={`Add sub-topic ${subTopic.title} to plan`}>
                        <Plus size={14} />
                      </Button>
                      <Button variant="ghost" size="sm" className="glass-button" aria-label={`Create brief for ${subTopic.title}`}>
                        <FileText size={14} />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Trending Topics */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <TrendingUp size={20} className="text-primary" />
            Trending Topics This Month
          </CardTitle>
          <CardDescription>
            Topics gaining momentum based on search volume and industry discussions
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {trendingTopics.length === 0 && (
              <div className="text-sm text-muted-foreground">No trending topics available.</div>
            )}
            {trendingTopics.map((topic, index) => (
              <div 
                key={index}
                className="flex items-center justify-between p-4 rounded-lg glass-button hover:bg-white/5 transition-colors"
              >
                <div className="flex-1">
                  <h4 className="font-medium">{topic.title}</h4>
                  <div className="flex items-center gap-3 mt-1 text-sm text-muted-foreground">
                    <span>{topic.volume}</span>
                    <Badge className="bg-green-500/20 border-green-500/50 text-green-400">
                      {topic.trend}
                    </Badge>
                  </div>
                  <p className="text-xs text-muted-foreground mt-1">{topic.reason}</p>
                </div>
                <div className="flex gap-1">
                  <Button variant="ghost" size="sm" className="glass-button" aria-label={`Add trending topic ${topic.title}`}>
                    <Plus size={14} />
                  </Button>
                  <Button variant="ghost" size="sm" className="glass-button" aria-label={`Search trends for ${topic.title}`}>
                    <Search size={14} />
                  </Button>
                </div>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default TopicIdeas;