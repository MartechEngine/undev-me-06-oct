"use client";

import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Progress } from "@/components/ui/progress";
import { 
  Sparkles, 
  Target, 
  TrendingUp, 
  BarChart3, 
  Download,
  Clock,
  CheckCircle,
  AlertCircle,
  Lightbulb,
  ArrowRight,
  Users,
  DollarSign
} from "lucide-react";

const StrategyGenerator = () => {
  const [selectedGoal, setSelectedGoal] = useState("");
  const [timeframe, setTimeframe] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);
  const [hasGenerated, setHasGenerated] = useState(false);

  const goalOptions = [
    { value: "improve-acs", label: "Improve ACS Score", description: "Optimize for AI search visibility" },
    { value: "boost-rankings", label: "Boost Rankings", description: "Increase SERP positions for target keywords" },
    { value: "increase-traffic", label: "Increase Traffic", description: "Drive more organic visitors to your site" },
    { value: "content-authority", label: "Content Authority", description: "Build topical authority in your niche" },
    { value: "competitor-outrank", label: "Outrank Competitors", description: "Surpass competitor performance" },
    { value: "conversion-optimization", label: "Conversion Optimization", description: "Improve conversion rates and ROI" }
  ];

  const mockStrategyData = {
    executiveSummary: {
      currentDCS: 28.5,
      targetDCS: 32.0,
      projectedGrowth: "15-25%",
      timeline: "3-6 months",
      confidence: 87
    },
    priorities: [
      {
        id: 1,
        title: "ACS Score Optimization",
        impact: "High",
        effort: "Medium",
        priority: 1,
        description: "Implement structured data and optimize for AI crawlers",
        tasks: [
          "Generate comprehensive LLM.txt file",
          "Add schema markup for all content",
          "Optimize for AI citation formats"
        ],
        timeline: "2-4 weeks",
        expectedImpact: "+4.2 ACS points"
      },
      {
        id: 2,
        title: "Content Gap Analysis & Creation",
        impact: "High", 
        effort: "High",
        priority: 2,
        description: "Fill critical content gaps identified in competitor analysis",
        tasks: [
          "Create 12 high-priority topic clusters",
          "Develop supporting pillar pages",
          "Implement internal linking strategy"
        ],
        timeline: "6-8 weeks",
        expectedImpact: "+15% organic traffic"
      },
      {
        id: 3,
        title: "Technical SEO Foundation",
        impact: "Medium",
        effort: "Low",
        priority: 3,
        description: "Address critical technical issues affecting crawlability",
        tasks: [
          "Fix Core Web Vitals issues",
          "Optimize site speed and performance",
          "Improve mobile experience"
        ],
        timeline: "2-3 weeks",
        expectedImpact: "+2.8 DCS points"
      }
    ],
    recommendations: [
      {
        category: "Quick Wins",
        items: [
          "Fix top 5 critical DCS issues (Est. impact: +3.2 points)",
          "Generate FAQ schema for product pages",
          "Optimize title tags for top 10 keywords"
        ]
      },
      {
        category: "Content Strategy",
        items: [
          "Create AI-optimized content briefs for Q1",
          "Develop topic cluster around 'AI marketing trends'", 
          "Refresh top 10 performing posts with current data"
        ]
      },
      {
        category: "Technical Optimization",
        items: [
          "Implement automated internal linking",
          "Set up ACS monitoring dashboard",
          "Configure competitor tracking alerts"
        ]
      }
    ]
  };

  const handleGenerate = () => {
    setIsGenerating(true);
    // Simulate AI generation
    setTimeout(() => {
      setIsGenerating(false);
      setHasGenerated(true);
    }, 3000);
  };

  const getPriorityColor = (priority: number) => {
    switch (priority) {
      case 1: return "bg-red-500/20 text-red-400";
      case 2: return "bg-orange-500/20 text-orange-400"; 
      case 3: return "bg-blue-500/20 text-blue-400";
      default: return "bg-gray-500/20 text-gray-400";
    }
  };

  const getImpactColor = (impact: string) => {
    switch (impact.toLowerCase()) {
      case "high": return "text-green-400";
      case "medium": return "text-yellow-400";
      case "low": return "text-blue-400";
      default: return "text-muted-foreground";
    }
  };

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div>
        <h1 className="text-3xl font-bold text-primary">
          AI Strategy Generator
        </h1>
        <p className="text-muted-foreground mt-2">
          Generate comprehensive SEO and marketing strategies with AI
        </p>
      </div>

      {!hasGenerated ? (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-primary" />
              Generate Strategic Plan
            </CardTitle>
            <CardDescription>
              Input your primary goal and let AI analyze your entire project to create a comprehensive strategy
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            <div className="space-y-4">
              <div>
                <label className="text-sm font-medium mb-2 block">Primary Goal</label>
                <Select value={selectedGoal} onValueChange={setSelectedGoal}>
                  <SelectTrigger aria-label="Select primary goal">
                    <SelectValue placeholder="Select your primary goal" />
                  </SelectTrigger>
                  <SelectContent>
                    {goalOptions.map((goal) => (
                      <SelectItem key={goal.value} value={goal.value}>
                        <div>
                          <div className="font-medium">{goal.label}</div>
                          <div className="text-xs text-muted-foreground">{goal.description}</div>
                        </div>
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              <div>
                <label className="text-sm font-medium mb-2 block">Target Timeframe</label>
                <Select value={timeframe} onValueChange={setTimeframe}>
                  <SelectTrigger aria-label="Select timeframe">
                    <SelectValue placeholder="Select timeframe" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="1-month">1 Month (Quick wins)</SelectItem>
                    <SelectItem value="3-months">3 Months (Standard)</SelectItem>
                    <SelectItem value="6-months">6 Months (Comprehensive)</SelectItem>
                    <SelectItem value="12-months">12 Months (Long-term)</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div>
                <label className="text-sm font-medium mb-2 block">Additional Context (Optional)</label>
                <Textarea 
                  placeholder="Any specific requirements, constraints, or focus areas..."
                  className="min-h-[100px]"
                  aria-label="Additional context"
                />
              </div>
            </div>

            {isGenerating ? (
              <div className="space-y-4">
                <div className="text-center">
                  <Sparkles className="h-8 w-8 text-primary mx-auto animate-pulse" />
                  <h3 className="text-lg font-semibold mt-2">Generating Your Strategy</h3>
                  <p className="text-sm text-muted-foreground">
                    AI is analyzing your project data and generating recommendations...
                  </p>
                </div>
                <Progress value={66} className="w-full" />
                <div className="text-xs text-center text-muted-foreground">
                  Analyzing DCS scores, content gaps, and competitor data...
                </div>
              </div>
            ) : (
              <Button 
                onClick={handleGenerate}
                className="w-full"
                disabled={!selectedGoal || !timeframe}
                aria-label="Generate AI strategy"
              >
                <Sparkles className="h-4 w-4 mr-2" />
                Generate AI Strategy
              </Button>
            )}
          </CardContent>
        </Card>
      ) : (
        <Tabs defaultValue="summary" className="space-y-6" aria-label="Strategy sections">
          <div className="flex items-center justify-between">
            <TabsList className="glass-nav">
              <TabsTrigger value="summary" aria-label="Executive Summary tab">Executive Summary</TabsTrigger>
              <TabsTrigger value="priorities" aria-label="Strategic Priorities tab">Strategic Priorities</TabsTrigger>
              <TabsTrigger value="roadmap" aria-label="Implementation Roadmap tab">Implementation Roadmap</TabsTrigger>
              <TabsTrigger value="recommendations" aria-label="AI Recommendations tab">AI Recommendations</TabsTrigger>
            </TabsList>

            <div className="flex items-center gap-2">
              <Button variant="outline" size="sm">
                <Download className="h-4 w-4 mr-2" />
                Export PDF
              </Button>
              <Button variant="outline" size="sm" asChild aria-label="Export to Reporting">
                <a href="../reporting">Export to Reporting</a>
              </Button>
              <Button variant="outline" size="sm" asChild aria-label="Add to Planner">
                <a href="../social-ads/SocialPlanner">Add to Planner</a>
              </Button>
            </div>
          </div>

          <TabsContent value="summary" className="space-y-6">
            {/* Key Metrics */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Current DCS</CardTitle>
                  <Target className="h-4 w-4 text-muted-foreground" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold">{mockStrategyData.executiveSummary.currentDCS}</div>
                  <p className="text-xs text-muted-foreground">Out of 35</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Target DCS</CardTitle>
                  <TrendingUp className="h-4 w-4 text-green-400" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold text-green-400">{mockStrategyData.executiveSummary.targetDCS}</div>
                  <p className="text-xs text-muted-foreground">+{mockStrategyData.executiveSummary.targetDCS - mockStrategyData.executiveSummary.currentDCS} points improvement</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Projected Growth</CardTitle>
                  <BarChart3 className="h-4 w-4 text-blue-400" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold text-blue-400">{mockStrategyData.executiveSummary.projectedGrowth}</div>
                  <p className="text-xs text-muted-foreground">Traffic increase</p>
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                  <CardTitle className="text-sm font-medium">Confidence</CardTitle>
                  <CheckCircle className="h-4 w-4 text-emerald-400" />
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold text-emerald-400">{mockStrategyData.executiveSummary.confidence}%</div>
                  <p className="text-xs text-muted-foreground">Success probability</p>
                </CardContent>
              </Card>
            </div>

            {/* Strategic Overview */}
            <Card>
              <CardHeader>
                <CardTitle>Strategic Overview</CardTitle>
                <CardDescription>AI-generated analysis based on your project data</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="prose prose-sm max-w-none text-muted-foreground">
                  <p>
                    Based on comprehensive analysis of your current DCS score (28.5/35), ACS performance, and competitive landscape, 
                    our AI has identified a clear path to achieve your goal of improving your ACS score within a 3-month timeframe.
                  </p>
                  <p>
                    The strategy focuses on three key pillars: <strong>ACS optimization</strong> for improved AI visibility, 
                    <strong>content gap analysis</strong> to capture missed opportunities, and <strong>technical foundation</strong> improvements 
                    for better crawlability and user experience.
                  </p>
                  <p>
                    With an 87% confidence rating, this strategy is projected to deliver 15-25% traffic growth and a 3.5+ point 
                    improvement in your DCS score, positioning you ahead of 2 out of 3 current competitors.
                  </p>
                </div>

                <div className="flex items-center gap-4 p-4 bg-primary/5 border border-primary/20 rounded-lg">
                  <Lightbulb className="h-5 w-5 text-primary" />
                  <div>
                    <h4 className="font-medium text-primary">Key Insight</h4>
                    <p className="text-sm text-muted-foreground mt-1">
                      Your current ACS score of B+ has significant room for improvement. Implementing structured data 
                      and optimizing for AI crawlers could yield the highest ROI in the shortest timeframe.
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="priorities" className="space-y-6">
            <div className="space-y-4">
              {mockStrategyData.priorities.map((priority) => (
                <Card key={priority.id}>
                  <CardHeader>
                    <div className="flex items-start justify-between">
                      <div className="flex items-start gap-3">
                        <Badge className={`${getPriorityColor(priority.priority)} font-medium`}>
                          Priority {priority.priority}
                        </Badge>
                        <div>
                          <CardTitle className="text-lg">{priority.title}</CardTitle>
                          <CardDescription className="mt-1">{priority.description}</CardDescription>
                        </div>
                      </div>
                      <div className="text-right text-sm">
                        <div className={`font-medium ${getImpactColor(priority.impact)}`}>
                          {priority.impact} Impact
                        </div>
                        <div className="text-muted-foreground">{priority.effort} Effort</div>
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div>
                        <h4 className="text-sm font-medium mb-2">Key Tasks</h4>
                        <ul className="space-y-1">
                          {priority.tasks.map((task, index) => (
                            <li key={index} className="text-sm text-muted-foreground flex items-start gap-2">
                              <CheckCircle className="h-4 w-4 text-green-400 mt-0.5 flex-shrink-0" />
                              {task}
                            </li>
                          ))}
                        </ul>
                      </div>
                      <div className="space-y-2">
                        <div className="flex items-center justify-between text-sm">
                          <span className="text-muted-foreground">Timeline:</span>
                          <span className="font-medium">{priority.timeline}</span>
                        </div>
                        <div className="flex items-center justify-between text-sm">
                          <span className="text-muted-foreground">Expected Impact:</span>
                          <span className="font-medium text-green-400">{priority.expectedImpact}</span>
                        </div>
                      </div>
                    </div>

                    <div className="flex justify-end">
                      <Button size="sm">
                        <ArrowRight className="h-4 w-4 mr-2" />
                        Start Implementation
                      </Button>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </TabsContent>

          <TabsContent value="roadmap" className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle>3-Month Implementation Roadmap</CardTitle>
                <CardDescription>Timeline and milestones for strategic execution</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-6">
                  {/* Month 1 */}
                  <div className="relative">
                    <div className="flex items-center gap-4 mb-4">
                      <div className="w-8 h-8 rounded-full bg-primary flex items-center justify-center text-sm font-bold text-primary-foreground">
                        1
                      </div>
                      <h3 className="text-lg font-semibold">Month 1: Foundation & Quick Wins</h3>
                    </div>
                    <div className="ml-12 space-y-2">
                      <div className="flex items-center gap-2 text-sm">
                        <CheckCircle className="h-4 w-4 text-green-400" />
                        <span>ACS optimization setup and LLM.txt generation</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm">
                        <CheckCircle className="h-4 w-4 text-green-400" />
                        <span>Fix critical technical SEO issues</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm">
                        <Clock className="h-4 w-4 text-yellow-400" />
                        <span>Begin content gap analysis</span>
                      </div>
                    </div>
                  </div>

                  {/* Month 2 */}
                  <div className="relative">
                    <div className="flex items-center gap-4 mb-4">
                      <div className="w-8 h-8 rounded-full bg-orange-500 flex items-center justify-center text-sm font-bold text-white">
                        2
                      </div>
                      <h3 className="text-lg font-semibold">Month 2: Content Development</h3>
                    </div>
                    <div className="ml-12 space-y-2">
                      <div className="flex items-center gap-2 text-sm">
                        <Clock className="h-4 w-4 text-yellow-400" />
                        <span>Create high-priority content clusters</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm">
                        <Clock className="h-4 w-4 text-yellow-400" />
                        <span>Implement internal linking strategy</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm">
                        <Clock className="h-4 w-4 text-yellow-400" />
                        <span>Optimize existing high-traffic pages</span>
                      </div>
                    </div>
                  </div>

                  {/* Month 3 */}
                  <div className="relative">
                    <div className="flex items-center gap-4 mb-4">
                      <div className="w-8 h-8 rounded-full bg-blue-500 flex items-center justify-center text-sm font-bold text-white">
                        3
                      </div>
                      <h3 className="text-lg font-semibold">Month 3: Optimization & Scaling</h3>
                    </div>
                    <div className="ml-12 space-y-2">
                      <div className="flex items-center gap-2 text-sm">
                        <AlertCircle className="h-4 w-4 text-blue-400" />
                        <span>Performance monitoring and adjustments</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm">
                        <AlertCircle className="h-4 w-4 text-blue-400" />
                        <span>Competitor response analysis</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm">
                        <AlertCircle className="h-4 w-4 text-blue-400" />
                        <span>Strategy refinement for next quarter</span>
                      </div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="recommendations" className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {mockStrategyData.recommendations.map((category, index) => (
                <Card key={index}>
                  <CardHeader>
                    <CardTitle className="text-lg">{category.category}</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <ul className="space-y-3">
                      {category.items.map((item, itemIndex) => (
                        <li key={itemIndex} className="flex items-start gap-2 text-sm">
                          <Lightbulb className="h-4 w-4 text-primary mt-0.5 flex-shrink-0" />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  </CardContent>
                </Card>
              ))}
            </div>

            <Card>
              <CardHeader>
                <CardTitle>Success Metrics & KPIs</CardTitle>
                <CardDescription>Key indicators to track strategy effectiveness</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="text-center p-4 border rounded-lg">
                    <Target className="h-6 w-6 mx-auto mb-2 text-primary" />
                    <div className="text-sm font-medium">DCS Score</div>
                    <div className="text-xs text-muted-foreground">Target: 32.0+</div>
                  </div>
                  <div className="text-center p-4 border rounded-lg">
                    <TrendingUp className="h-6 w-6 mx-auto mb-2 text-green-400" />
                    <div className="text-sm font-medium">Organic Traffic</div>
                    <div className="text-xs text-muted-foreground">Target: +20%</div>
                  </div>
                  <div className="text-center p-4 border rounded-lg">
                    <Users className="h-6 w-6 mx-auto mb-2 text-blue-400" />
                    <div className="text-sm font-medium">Keyword Rankings</div>
                    <div className="text-xs text-muted-foreground">Target: Top 3 positions</div>
                  </div>
                  <div className="text-center p-4 border rounded-lg">
                    <DollarSign className="h-6 w-6 mx-auto mb-2 text-primary" />
                    <div className="text-sm font-medium">ACS Score</div>
                    <div className="text-xs text-muted-foreground">Target: A+ Rating</div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      )}
    </div>
  );
};

export default StrategyGenerator;