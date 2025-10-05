"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip } from "recharts";
import { Upload, Brain, AlertCircle, FileText } from "lucide-react";

const IntentAnalyzer = () => {
  const [keywords, setKeywords] = useState("");
  const [isAnalyzing, setIsAnalyzing] = useState(false);

  // Sample data for intent distribution
  const intentData = [
    { name: "Informational", value: 45, color: "#8b5cf6" },
    { name: "Commercial", value: 30, color: "#06b6d4" },
    { name: "Navigational", value: 15, color: "#10b981" },
    { name: "Transactional", value: 10, color: "#f59e0b" }
  ];

  // Sample misaligned content data
  const misalignedContent = [
    {
      page: "/blog/best-seo-tools",
      currentIntent: "Informational",
      keywordIntent: "Commercial",
      alignmentScore: 35,
      recommendations: "Add product comparisons and pricing information"
    },
    {
      page: "/services/seo-audit",
      currentIntent: "Informational", 
      keywordIntent: "Commercial",
      alignmentScore: 42,
      recommendations: "Include clear CTAs and service details"
    },
    {
      page: "/how-to-optimize-content",
      currentIntent: "Commercial",
      keywordIntent: "Informational",
      alignmentScore: 28,
      recommendations: "Focus on educational content and tutorials"
    }
  ];

  // Sample analyzed keywords
  const analyzedKeywords = [
    {
      keyword: "best SEO tools",
      intent: "Commercial",
      confidence: 92,
      serpFeatures: ["Shopping Results", "Reviews"],
      contentSuggestion: "Product comparison article with pricing"
    },
    {
      keyword: "how to do keyword research",
      intent: "Informational",
      confidence: 88,
      serpFeatures: ["People Also Ask", "Featured Snippet"],
      contentSuggestion: "Step-by-step tutorial guide"
    },
    {
      keyword: "buy SEO software",
      intent: "Transactional",
      confidence: 95,
      serpFeatures: ["Ads", "Shopping"],
      contentSuggestion: "Product pages with purchase options"
    },
    {
      keyword: "SEMrush login",
      intent: "Navigational",
      confidence: 98,
      serpFeatures: ["Site Links"],
      contentSuggestion: "Not applicable - navigational query"
    }
  ];

  const getIntentColor = (intent: string) => {
    switch (intent) {
      case "Informational": return "bg-purple-500/20 border-purple-500/50 text-purple-400";
      case "Commercial": return "bg-cyan-500/20 border-cyan-500/50 text-cyan-400";
      case "Navigational": return "bg-green-500/20 border-green-500/50 text-green-400";
      case "Transactional": return "bg-yellow-500/20 border-yellow-500/50 text-yellow-400";
      default: return "bg-gray-500/20 border-gray-500/50 text-gray-400";
    }
  };

  const handleAnalyze = () => {
    setIsAnalyzing(true);
    // Simulate analysis
    setTimeout(() => {
      setIsAnalyzing(false);
    }, 3000);
  };

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex justify-between items-start">
        <div>
          <PageTitle subtitle="Analyze search intent and optimize content alignment">
            Intent Analyzer
          </PageTitle>
        </div>
        <div className="flex gap-2">
          <Button variant="outline" className="glass-button" asChild aria-label="Open Reporting">
            <a href="../reporting">Reporting</a>
          </Button>
          <Button variant="outline" className="glass-button" aria-label="Import CSV">
            <Upload className="h-4 w-4 mr-2" />
            Import CSV
          </Button>
        </div>
      </div>

      {/* Keyword Input Section */}
      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle>Keyword Analysis</CardTitle>
          <CardDescription>Analyze search intent for your target keywords</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <label className="text-sm font-medium mb-2 block">Keywords to Analyze</label>
            <Textarea
              placeholder="Enter keywords (one per line or comma-separated)..."
              value={keywords}
              onChange={(e) => setKeywords(e.target.value)}
              className="bg-white/5 border-white/10 focus:border-primary/50 min-h-[100px]"
              aria-label="Keywords to analyze"
            />
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="text-sm font-medium mb-2 block">Analysis Type</label>
              <Select defaultValue="comprehensive">
                <SelectTrigger className="bg-white/5 border-white/10" aria-label="Select analysis type">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="quick">Quick Analysis</SelectItem>
                  <SelectItem value="comprehensive">Comprehensive</SelectItem>
                  <SelectItem value="competitor">With Competitor Analysis</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div>
              <label className="text-sm font-medium mb-2 block">Market</label>
              <Select defaultValue="us">
                <SelectTrigger className="bg-white/5 border-white/10" aria-label="Select market">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="us">United States</SelectItem>
                  <SelectItem value="uk">United Kingdom</SelectItem>
                  <SelectItem value="ca">Canada</SelectItem>
                </SelectContent>
              </Select>
            </div>
            
            <div className="flex flex-col justify-end">
              <Button 
                onClick={handleAnalyze}
                disabled={isAnalyzing || !keywords.trim()}
                aria-label="Analyze intent"
              >
                {isAnalyzing ? (
                  <>
                    <Brain className="h-4 w-4 mr-2 animate-pulse" />
                    Analyzing...
                  </>
                ) : (
                  <>
                    <Brain className="h-4 w-4 mr-2" />
                    Analyze Intent
                  </>
                )}
              </Button>
            </div>
          </div>

          {isAnalyzing && (
            <div className="space-y-2">
              <div className="text-sm text-muted-foreground">Analyzing search intent...</div>
              <Progress value={66} className="w-full" />
            </div>
          )}
        </CardContent>
      </Card>

      {/* Results Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Intent Distribution */}
        <Card className="glass-card border-white/10">
          <CardHeader>
            <CardTitle>Intent Distribution</CardTitle>
            <CardDescription>Breakdown of search intent types</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={intentData}
                    cx="50%"
                    cy="50%"
                    outerRadius={80}
                    dataKey="value"
                    label={({ name, value }) => `${name}: ${value}%`}
                  >
                    {intentData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        {/* Content Alignment */}
        <Card className="glass-card border-white/10">
          <CardHeader>
            <CardTitle>Content Alignment Score</CardTitle>
            <CardDescription>How well your content matches search intent</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="text-center">
                <div className="text-4xl font-bold text-orange-400 mb-2">68%</div>
                <div className="text-sm text-muted-foreground">Average alignment score</div>
              </div>
              
              <div className="space-y-3">
                <div className="flex justify-between text-sm">
                  <span>Informational Content</span>
                  <span className="text-green-400">85%</span>
                </div>
                <Progress value={85} className="bg-white/10" />
                
                <div className="flex justify-between text-sm">
                  <span>Commercial Content</span>
                  <span className="text-orange-400">52%</span>
                </div>
                <Progress value={52} className="bg-white/10" />
                
                <div className="flex justify-between text-sm">
                  <span>Transactional Content</span>
                  <span className="text-red-400">35%</span>
                </div>
                <Progress value={35} className="bg-white/10" />
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Analyzed Keywords Table */}
      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle>Keyword Intent Analysis</CardTitle>
          <CardDescription>Detailed intent classification for your keywords</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left py-3 px-2 font-medium">Keyword</th>
                  <th className="text-left py-3 px-2 font-medium">Intent</th>
                  <th className="text-left py-3 px-2 font-medium">Confidence</th>
                  <th className="text-left py-3 px-2 font-medium">SERP Features</th>
                  <th className="text-left py-3 px-2 font-medium">Content Suggestion</th>
                </tr>
              </thead>
              <tbody>
                {isAnalyzing && (
                  <tr>
                    <td colSpan={5} className="py-6 text-center">
                      <div className="space-y-3" aria-label="Analyzing keywords">
                        {Array.from({ length: 3 }).map((_, i) => (
                          <div key={i} className="h-8 w-full bg-muted rounded animate-pulse" />
                        ))}
                      </div>
                    </td>
                  </tr>
                )}
                {!isAnalyzing && analyzedKeywords.length === 0 && (
                  <tr>
                    <td colSpan={5} className="py-6 text-center text-sm text-muted-foreground">
                      No keywords analyzed yet. Enter keywords and click "Analyze Intent".
                    </td>
                  </tr>
                )}
                {!isAnalyzing && analyzedKeywords.map((keyword, index) => (
                  <tr key={index} className="border-b border-white/5 hover:bg-white/5 transition-colors">
                    <td className="py-3 px-2 font-medium">{keyword.keyword}</td>
                    <td className="py-3 px-2">
                      <Badge variant="outline" className={getIntentColor(keyword.intent)}>
                        {keyword.intent}
                      </Badge>
                    </td>
                    <td className="py-3 px-2">
                      <div className="flex items-center gap-2">
                        <div className="w-12 bg-white/10 rounded-full h-2">
                          <div 
                            className="bg-primary h-2 rounded-full transition-all duration-300"
                            style={{ width: `${keyword.confidence}%` }}
                          />
                        </div>
                        <span className="text-sm">{keyword.confidence}%</span>
                      </div>
                    </td>
                    <td className="py-3 px-2">
                      <div className="flex flex-wrap gap-1">
                        {keyword.serpFeatures.map((feature, idx) => (
                          <Badge key={idx} variant="outline" className="text-xs bg-blue-500/20 border-blue-500/50 text-blue-400">
                            {feature}
                          </Badge>
                        ))}
                      </div>
                    </td>
                    <td className="py-3 px-2 text-sm text-muted-foreground">
                      {keyword.contentSuggestion}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {/* Misaligned Content */}
      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <AlertCircle className="h-5 w-5 text-orange-400" />
            Content Alignment Issues
          </CardTitle>
          <CardDescription>Pages that don't match their target keyword intent</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-4">
            {misalignedContent.map((content, index) => (
              <div key={index} className="p-4 rounded-lg glass-button hover:bg-white/5 transition-all">
                <div className="flex items-start justify-between gap-4">
                  <div className="flex-1">
                    <h4 className="font-medium mb-2">{content.page}</h4>
                    <div className="flex items-center gap-4 mb-2">
                      <div className="flex items-center gap-2">
                        <span className="text-sm text-muted-foreground">Current:</span>
                        <Badge variant="outline" className={getIntentColor(content.currentIntent)}>
                          {content.currentIntent}
                        </Badge>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm text-muted-foreground">Should be:</span>
                        <Badge variant="outline" className={getIntentColor(content.keywordIntent)}>
                          {content.keywordIntent}
                        </Badge>
                      </div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm text-muted-foreground">Score:</span>
                        <span className="text-sm font-medium text-orange-400">{content.alignmentScore}%</span>
                      </div>
                    </div>
                    <p className="text-sm text-muted-foreground">{content.recommendations}</p>
                  </div>
                  <Button size="sm" variant="outline" className="glass-button">
                    <FileText className="h-4 w-4 mr-2" />
                    Optimize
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

export default IntentAnalyzer;