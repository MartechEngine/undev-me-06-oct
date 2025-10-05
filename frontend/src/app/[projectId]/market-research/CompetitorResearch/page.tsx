"use client";

import React, { useEffect, useMemo, useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Progress } from "@/components/ui/progress";
import { 
  Search, 
  Globe, 
  Eye,
  Target,
  Brain,
  Link,
  Image as ImageIcon,
  AlertCircle,
  CheckCircle,
  Zap
} from "lucide-react";
import { useRouteParams } from "@/lib/useRouteParams";
import { useMarketAnalyses, useAddCompetitorAnalysis, useCompetitorMap } from "@/hooks/useApi";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import PageTitle from "@/components/common/PageTitle";

const CompetitorResearch = () => {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = useMemo(() => Number(projectId), [projectId]);

  const [competitorDomain, setCompetitorDomain] = useState("");
  const [selectedTab, setSelectedTab] = useState("overview");
  const { data: analyses } = useMarketAnalyses({ project_id: projectIdNum });
  const [explorerId, setExplorerId] = useState<string | undefined>(undefined);
  useEffect(() => {
    if (!explorerId && Array.isArray(analyses) && analyses.length > 0) {
      setExplorerId(analyses[0].explorer_id);
    }
  }, [analyses, explorerId]);
  const { data: compMap, refetch: refetchMap } = useCompetitorMap(explorerId);
  const { mutateAsync: addCompetitor, isPending: adding } = useAddCompetitorAnalysis();

  // Optional fallback display if map not loaded yet
  const competitorMap = (compMap?.competitors as Array<Record<string, unknown>> | undefined) || [];

  const topKeywords = [
    { keyword: "digital marketing", position: 2, volume: 49500, difficulty: 78, url: "/services" },
    { keyword: "SEO services", position: 4, volume: 22100, difficulty: 65, url: "/seo" },
    { keyword: "content marketing", position: 1, volume: 18100, difficulty: 58, url: "/content" },
    { keyword: "PPC management", position: 3, volume: 12100, difficulty: 72, url: "/ppc" },
    { keyword: "social media marketing", position: 5, volume: 27000, difficulty: 55, url: "/social" }
  ];

  const backlinks = [
    { domain: "authority-site.com", da: 85, referring: true, opportunity: "High" },
    { domain: "industry-blog.com", da: 72, referring: false, opportunity: "Medium" },
    { domain: "tech-news.com", da: 78, referring: false, opportunity: "High" },
    { domain: "marketing-hub.com", da: 68, referring: true, opportunity: "Low" },
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="glass-card p-6 rounded-xl">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <PageTitle subtitle="Analyze competitor performance and discover new opportunities">
              Competitor Research
            </PageTitle>
            <div className="mt-2 flex gap-2">
              <Button variant="outline" className="glass-button" asChild aria-label="Open Competitive Snapshot">
                <a href={`/${projectId}/dcs-acs/competitive-snapshot`}>Competitive Snapshot</a>
              </Button>
              <Button variant="outline" className="glass-button" asChild aria-label="Open SEO Toolkit Competitors">
                <a href={`/${projectId}/seo-toolkit/competitors`}>SEO Toolkit Competitors</a>
              </Button>
            </div>
          </div>
          
          <div className="flex gap-2">
            <Button variant="outline" className="glass-button" aria-label="Find new competitors">
              <Target size={16} className="mr-2" />
              Find New Competitors
            </Button>
            <Button className="bg-primary hover:bg-primary/90" aria-label="Run AI competitor analysis">
              <Brain size={16} className="mr-2" />
              AI Competitor Analysis
            </Button>
          </div>
        </div>
      </div>

      {/* Competitor Input */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Globe className="h-5 w-5" />
            Analyze Competitor
          </CardTitle>
          <CardDescription>
            Enter a competitor domain to get detailed insights
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col md:flex-row gap-4">
            <div className="md:w-64">
              <Select value={explorerId} onValueChange={setExplorerId}>
                <SelectTrigger className="w-full" aria-label="Select analysis">
                  <SelectValue placeholder="Select Analysis" />
                </SelectTrigger>
                <SelectContent>
                  {(analyses || []).map((a) => (
                    <SelectItem key={a.explorer_id} value={a.explorer_id}>{a.market_name} ({a.status})</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex-1">
              <Input 
                placeholder="competitor-domain.com"
                value={competitorDomain}
                onChange={(e) => setCompetitorDomain(e.target.value)}
                className="glass-button"
                aria-label="Competitor domain"
              />
            </div>
            <Button 
              disabled={!competitorDomain || !explorerId || adding}
              onClick={async () => {
                if (!explorerId || !competitorDomain) return;
                await addCompetitor({ explorerId, competitor_name: competitorDomain });
                setCompetitorDomain("");
                refetchMap();
              }}
              aria-label="Analyze competitor domain"
            >
              <Search size={16} className="mr-2" />
              {adding ? 'Adding…' : 'Analyze'}
            </Button>
          </div>
          {(!analyses || analyses.length === 0) && (
            <p className="text-xs text-muted-foreground mt-2">No Market Explorer analyses found. Create one in Market Explorer first.</p>
          )}
          {(!compMap || !compMap?.insights || compMap.insights.length === 0) && (
            <Card>
              <CardHeader>
                <CardTitle>Insights</CardTitle>
                <CardDescription>Generated from competitor analysis</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="text-sm text-muted-foreground">No insights yet.</div>
              </CardContent>
            </Card>
          )}
        </CardContent>
      </Card>

      {/* Visual Competitor Map */}
      <Card>
        <CardHeader>
          <CardTitle>Competitive Landscape</CardTitle>
          <CardDescription>
            Your position vs competitors (DCS vs ACS scores)
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="relative h-80 bg-gradient-to-br from-background/50 to-background/20 rounded-lg p-4">
            {/* Axis Labels */}
            <div className="absolute bottom-2 left-1/2 transform -translate-x-1/2 text-sm text-muted-foreground">
              Digital Command Score (DCS) →
            </div>
            <div className="absolute top-1/2 left-2 transform -translate-y-1/2 -rotate-90 text-sm text-muted-foreground">
              AI Citation Score (ACS) ↑
            </div>
            
            {/* Competitor Bubbles (approximate placement if config is present) */}
            {competitorMap.map((competitor: { x?: number; y?: number; traffic?: number; name?: string; company_name?: string }, index: number) => (
              <div
                key={index}
                className={`absolute transform -translate-x-1/2 -translate-y-1/2 bg-primary/70 rounded-full flex items-center justify-center text-white text-xs font-medium shadow-lg cursor-pointer hover:scale-110 transition-transform`}
                style={{
                  left: `${((competitor?.x ?? index * 15) % 100) * 0.8 + 10}%`,
                  bottom: `${((competitor?.y ?? index * 10) % 100) * 0.8 + 10}%`,
                  width: `${Math.max(40, Number(competitor?.traffic || 100000) / 250000 * 80)}px`,
                  height: `${Math.max(40, Number(competitor?.traffic || 100000) / 250000 * 80)}px`
                }}
                title={`${competitor?.name || competitor?.company_name || 'Competitor'}: Traffic: ${Number(competitor?.traffic || 0).toLocaleString()}`}
              >
                {competitor?.name?.includes('Your') ? 'YOU' : index}
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      <Tabs value={selectedTab} onValueChange={setSelectedTab} className="space-y-4" aria-label="Competitor research tabs">
        <TabsList className="glass-nav">
          <TabsTrigger value="overview" aria-label="Overview tab">Overview</TabsTrigger>
          <TabsTrigger value="organic" aria-label="Organic research tab">Organic Research</TabsTrigger>
          <TabsTrigger value="ai-readiness" aria-label="AI readiness tab">AI Readiness Gap</TabsTrigger>
          <TabsTrigger value="backlinks" aria-label="Backlink opportunities tab">Backlink Opportunities</TabsTrigger>
          <TabsTrigger value="visual" aria-label="Visual content tab">Visual Content</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-4">
          {compMap?.insights && compMap.insights.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Insights</CardTitle>
                <CardDescription>Generated from competitor analysis</CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="list-disc pl-5 space-y-1 text-sm">
                  {compMap.insights.map((i, idx) => (<li key={idx} className="text-muted-foreground">{i}</li>))}
                </ul>
              </CardContent>
            </Card>
          )}
          {/* Side-by-side Comparison */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Your Performance</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex justify-between items-center">
                  <span className="text-muted-foreground">DCS Score</span>
                  <Badge className="bg-primary/20 text-primary">87/100</Badge>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-muted-foreground">ACS Score</span>
                  <Badge className="bg-cyan-400/20 text-cyan-400">A+</Badge>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-muted-foreground">Est. Traffic</span>
                  <span className="font-medium">125,000/mo</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-muted-foreground">Schema Coverage</span>
                  <span className="font-medium">85%</span>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Top Competitor</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex justify-between items-center">
                  <span className="text-muted-foreground">DCS Score</span>
                  <Badge className="bg-red-500/20 text-red-400">94/100</Badge>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-muted-foreground">ACS Score</span>
                  <Badge className="bg-orange-500/20 text-orange-400">B+</Badge>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-muted-foreground">Est. Traffic</span>
                  <span className="font-medium">200,000/mo</span>
                </div>
                <div className="flex justify-between items-center">
                  <span className="text-muted-foreground">Schema Coverage</span>
                  <span className="font-medium">92%</span>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="organic" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle>Top Organic Keywords</CardTitle>
              <CardDescription>
                Competitor's highest performing organic keywords
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left p-3 font-medium">Keyword</th>
                      <th className="text-left p-3 font-medium">Position</th>
                      <th className="text-left p-3 font-medium">Volume</th>
                      <th className="text-left p-3 font-medium">Difficulty</th>
                      <th className="text-left p-3 font-medium">Landing Page</th>
                      <th className="text-left p-3 font-medium">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {topKeywords.length === 0 && (
                      <tr>
                        <td colSpan={6} className="p-6 text-center text-sm text-muted-foreground">No keywords yet.</td>
                      </tr>
                    )}
                    {topKeywords.map((item, index) => (
                      <tr key={index} className="border-b border-white/5 hover:bg-white/5">
                        <td className="p-3 font-medium">{item.keyword}</td>
                        <td className="p-3">
                          <Badge 
                            variant="outline"
                            className={item.position <= 3 ? "bg-green-500/20 border-green-500/50 text-green-400" : "bg-orange-500/20 border-orange-500/50 text-orange-400"}
                          >
                            #{item.position}
                          </Badge>
                        </td>
                        <td className="p-3">{item.volume.toLocaleString()}/mo</td>
                        <td className="p-3">
                          <span className={item.difficulty > 70 ? "text-red-400" : item.difficulty > 50 ? "text-orange-400" : "text-green-400"}>
                            {item.difficulty}
                          </span>
                        </td>
                        <td className="p-3 text-muted-foreground text-sm">{item.url}</td>
                        <td className="p-3">
                          <div className="flex gap-1">
                            <Button variant="ghost" size="sm" className="glass-button" aria-label={`View landing page ${item.url}`}>
                              <Eye size={14} />
                            </Button>
                            <Button variant="ghost" size="sm" className="glass-button" aria-label={`Target keyword ${item.keyword}`}>
                              <Target size={14} />
                            </Button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="ai-readiness" className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Brain className="h-5 w-5 text-cyan-400" />
                  AI Readiness Comparison
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-3">
                  <div>
                    <div className="flex justify-between mb-1">
                      <span className="text-sm">Schema Implementation</span>
                      <span className="text-sm">Your: 85% | Theirs: 92%</span>
                    </div>
                    <Progress value={85} className="h-2" />
                  </div>
                  <div>
                    <div className="flex justify-between mb-1">
                      <span className="text-sm">Structured Data Variety</span>
                      <span className="text-sm">Your: 12 | Theirs: 15</span>
                    </div>
                    <Progress value={80} className="h-2" />
                  </div>
                  <div>
                    <div className="flex justify-between mb-1">
                      <span className="text-sm">Content Parsability</span>
                      <span className="text-sm">Your: A+ | Theirs: A</span>
                    </div>
                    <Progress value={95} className="h-2" />
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>AI Optimization Gaps</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <div className="flex items-start gap-2 p-3 rounded-lg bg-orange-500/10">
                    <AlertCircle size={16} className="text-orange-400 mt-0.5" />
                    <div>
                      <div className="font-medium text-orange-400">Missing Schema Types</div>
                      <div className="text-sm text-muted-foreground">They use Product, Review, FAQ schemas</div>
                    </div>
                  </div>
                  <div className="flex items-start gap-2 p-3 rounded-lg bg-blue-500/10">
                    <Zap size={16} className="text-blue-400 mt-0.5" />
                    <div>
                      <div className="font-medium text-blue-400">LLM.txt Optimization</div>
                      <div className="text-sm text-muted-foreground">Their robots policy is more restrictive</div>
                    </div>
                  </div>
                  <div className="flex items-start gap-2 p-3 rounded-lg bg-green-500/10">
                    <CheckCircle size={16} className="text-green-400 mt-0.5" />
                    <div>
                      <div className="font-medium text-green-400">Content Structure</div>
                      <div className="text-sm text-muted-foreground">Your content is more AI-readable</div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="backlinks" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Link className="h-5 w-5" />
                Backlink Opportunities
              </CardTitle>
              <CardDescription>
                High-authority domains linking to competitors but not to you
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {backlinks.length === 0 && (
                  <div className="text-sm text-muted-foreground">No backlink opportunities yet.</div>
                )}
                {backlinks.map((link, index) => (
                  <div key={index} className="flex items-center justify-between p-4 rounded-lg glass-button hover:bg-white/5 transition-colors">
                    <div className="flex items-center gap-4">
                      <div>
                        <div className="font-medium">{link.domain}</div>
                        <div className="text-sm text-muted-foreground">DA: {link.da}</div>
                      </div>
                      <Badge 
                        variant={link.referring ? "default" : "outline"}
                        className={link.referring ? "bg-green-500/20 text-green-400" : ""}
                      >
                        {link.referring ? "Links to You" : "Opportunity"}
                      </Badge>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge 
                        variant="outline"
                        className={link.opportunity === "High" ? "border-green-500/50 text-green-400" : link.opportunity === "Medium" ? "border-orange-500/50 text-orange-400" : "border-gray-500/50"}
                      >
                        {link.opportunity} Value
                      </Badge>
                      <Button variant="ghost" size="sm" className="glass-button" aria-label={`Preview backlink domain ${link.domain}`}>
                        <Eye size={14} />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="visual" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <ImageIcon className="h-5 w-5" />
                Visual Content Analysis
              </CardTitle>
              <CardDescription>
                AI-powered analysis of competitor's visual design and UX patterns
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-12">
                <div className="text-muted-foreground">
                  Visual analysis will appear here once you analyze a competitor domain
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default CompetitorResearch;