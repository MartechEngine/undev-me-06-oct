"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
// removed unused Select imports
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Link2, Search, Target, ExternalLink, Mail } from "lucide-react";

const LinkIntersect = () => {
  const [competitor1, setCompetitor1] = useState("");
  const [competitor2, setCompetitor2] = useState("");
  const [competitor3, setCompetitor3] = useState("");

  const intersectResults = [
    {
      domain: "authoritative-blog.com",
      domainAuthority: 78,
      linksToComp1: true,
      linksToComp2: true,
      linksToComp3: false,
      linksToMe: false,
      articleUrl: "/digital-marketing-trends-2024",
      contactEmail: "editor@authoritative-blog.com",
      lastPost: "2024-01-10"
    },
    {
      domain: "industry-magazine.net",
      domainAuthority: 85,
      linksToComp1: true,
      linksToComp2: false,
      linksToComp3: true,
      linksToMe: false,
      articleUrl: "/seo-tools-review",
      contactEmail: "contact@industry-magazine.net",
      lastPost: "2024-01-08"
    },
    {
      domain: "marketing-hub.org",
      domainAuthority: 72,
      linksToComp1: true,
      linksToComp2: true,
      linksToComp3: true,
      linksToMe: false,
      articleUrl: "/best-marketing-software",
      contactEmail: "hello@marketing-hub.org",
      lastPost: "2024-01-12"
    },
    {
      domain: "tech-insights.com",
      domainAuthority: 69,
      linksToComp1: false,
      linksToComp2: true,
      linksToComp3: true,
      linksToMe: false,
      articleUrl: "/business-growth-tools",
      contactEmail: "team@tech-insights.com",
      lastPost: "2024-01-05"
    }
  ];

  const opportunityCategories = [
    {
      title: "High Priority",
      description: "Links to 2+ competitors, high DA",
      count: 12,
      domains: intersectResults.filter(r => 
        (r.linksToComp1 && r.linksToComp2) || 
        (r.linksToComp1 && r.linksToComp3) || 
        (r.linksToComp2 && r.linksToComp3)
      ).slice(0, 3)
    },
    {
      title: "Medium Priority", 
      description: "Links to 1 competitor, good DA",
      count: 18,
      domains: intersectResults.filter(r => 
        (r.linksToComp1 && !r.linksToComp2 && !r.linksToComp3) ||
        (!r.linksToComp1 && r.linksToComp2 && !r.linksToComp3) ||
        (!r.linksToComp1 && !r.linksToComp2 && r.linksToComp3)
      ).slice(0, 3)
    }
  ];

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div>
        <PageTitle subtitle="Find sites that link to your competitors but not to you">Link Intersect</PageTitle>
        <div className="mt-2 flex gap-2">
          <Button variant="outline" className="glass-button" asChild aria-label="Open Backlinks">
            <a href="../Backlinks">Backlinks</a>
          </Button>
          <Button variant="outline" className="glass-button" asChild aria-label="Open Outreach">
            <a href="../Outreach">Outreach</a>
          </Button>
        </div>
      </div>

      {/* Competitor Setup */}
      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Target className="h-5 w-5" />
            Competitor Link Analysis
          </CardTitle>
          <CardDescription>
            Enter up to 3 competitor domains to find link opportunities
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Input
              placeholder="Competitor 1 domain..."
              value={competitor1}
              onChange={(e) => setCompetitor1(e.target.value)}
              aria-label="Competitor 1 domain"
            />
            <Input
              placeholder="Competitor 2 domain..."
              value={competitor2}
              onChange={(e) => setCompetitor2(e.target.value)}
              aria-label="Competitor 2 domain"
            />
            <Input
              placeholder="Competitor 3 domain..."
              value={competitor3}
              onChange={(e) => setCompetitor3(e.target.value)}
              aria-label="Competitor 3 domain"
            />
          </div>
          <Button className="gradient-primary" aria-label="Find link opportunities">
            <Search className="h-4 w-4 mr-2" />
            Find Link Opportunities
          </Button>
        </CardContent>
      </Card>

      <Tabs defaultValue="opportunities" className="space-y-6" aria-label="Link Intersect tabs">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="opportunities" aria-label="Opportunities tab">Opportunities</TabsTrigger>
          <TabsTrigger value="analysis" aria-label="Full analysis tab">Full Analysis</TabsTrigger>
          <TabsTrigger value="outreach" aria-label="Outreach tab">Outreach List</TabsTrigger>
        </TabsList>

        <TabsContent value="opportunities" className="space-y-6" aria-label="Opportunities content">
          {/* Opportunity Categories */}
          {opportunityCategories.length === 0 && (
            <div className="text-sm text-muted-foreground">No opportunity categories.</div>
          )}
          {opportunityCategories.map((category, index) => (
            <Card key={index} className="glass-card border-white/10">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="flex items-center gap-2">
                      <Link2 className="h-5 w-5" />
                      {category.title}
                    </CardTitle>
                    <CardDescription>{category.description}</CardDescription>
                  </div>
                  <Badge variant="default">{category.count} domains</Badge>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {category.domains.length === 0 && (
                    <div className="text-sm text-muted-foreground">No domains in this category.</div>
                  )}
                  {category.domains.map((domain, i) => (
                    <div key={i} className="flex items-center justify-between p-3 rounded-lg bg-white/5">
                      <div className="flex items-center gap-4">
                        <div>
                          <div className="font-medium">{domain.domain}</div>
                          <div className="text-sm text-muted-foreground">
                            DA: {domain.domainAuthority} • Last post: {domain.lastPost}
                          </div>
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <div className="flex gap-1">
                          {domain.linksToComp1 && <Badge variant="secondary" className="text-xs">C1</Badge>}
                          {domain.linksToComp2 && <Badge variant="secondary" className="text-xs">C2</Badge>}
                          {domain.linksToComp3 && <Badge variant="secondary" className="text-xs">C3</Badge>}
                        </div>
                        <Button variant="outline" size="sm" aria-label={`View ${domain.articleUrl}`}>
                          <ExternalLink className="h-3 w-3 mr-1" />
                          View
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          ))}
        </TabsContent>

        <TabsContent value="analysis" className="space-y-6" aria-label="Full analysis content">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Complete Link Intersect Analysis</CardTitle>
              <CardDescription>All domains that link to competitors but not to you</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left py-3 px-4">Domain</th>
                      <th className="text-left py-3 px-4">DA</th>
                      <th className="text-left py-3 px-4">Links To</th>
                      <th className="text-left py-3 px-4">Relevant Page</th>
                      <th className="text-left py-3 px-4">Contact</th>
                      <th className="text-left py-3 px-4">Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {intersectResults.length === 0 && (
                      <tr>
                        <td colSpan={6} className="py-6 text-center text-sm text-muted-foreground">No intersecting domains.</td>
                      </tr>
                    )}
                    {intersectResults.map((result, index) => (
                      <tr key={index} className="border-b border-white/5">
                        <td className="py-3 px-4 font-medium">{result.domain}</td>
                        <td className="py-3 px-4">
                          <Badge variant={result.domainAuthority >= 70 ? 'default' : result.domainAuthority >= 40 ? 'secondary' : 'destructive'}>
                            {result.domainAuthority}
                          </Badge>
                        </td>
                        <td className="py-3 px-4">
                          <div className="flex gap-1">
                            {result.linksToComp1 && <Badge variant="secondary" className="text-xs">C1</Badge>}
                            {result.linksToComp2 && <Badge variant="secondary" className="text-xs">C2</Badge>}
                            {result.linksToComp3 && <Badge variant="secondary" className="text-xs">C3</Badge>}
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          <a href={result.articleUrl} className="text-primary hover:underline text-sm">
                            {result.articleUrl}
                          </a>
                        </td>
                        <td className="py-3 px-4 text-sm text-muted-foreground">
                          {result.contactEmail}
                        </td>
                        <td className="py-3 px-4">
                          <Button variant="outline" size="sm" aria-label={`Start outreach to ${result.contactEmail}`}>
                            <Mail className="h-3 w-3 mr-1" />
                            Outreach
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

        <TabsContent value="outreach" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card className="glass-card border-white/10">
              <CardHeader>
                <CardTitle>Outreach Campaign</CardTitle>
                <CardDescription>Manage your link building outreach</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div className="text-center p-4 rounded-lg bg-white/5">
                    <div className="text-2xl font-bold text-primary">24</div>
                    <div className="text-sm text-muted-foreground">To Contact</div>
                  </div>
                  <div className="text-center p-4 rounded-lg bg-white/5">
                    <div className="text-2xl font-bold text-yellow-400">8</div>
                    <div className="text-sm text-muted-foreground">Pending</div>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div className="text-center p-4 rounded-lg bg-white/5">
                    <div className="text-2xl font-bold text-green-400">5</div>
                    <div className="text-sm text-muted-foreground">Successful</div>
                  </div>
                  <div className="text-center p-4 rounded-lg bg-white/5">
                    <div className="text-2xl font-bold text-red-400">2</div>
                    <div className="text-sm text-muted-foreground">Declined</div>
                  </div>
                </div>
                <Button className="w-full gradient-primary">
                  <Mail className="h-4 w-4 mr-2" />
                  Start Outreach Campaign
                </Button>
              </CardContent>
            </Card>

            <Card className="glass-card border-white/10">
              <CardHeader>
                <CardTitle>Template Library</CardTitle>
                <CardDescription>Pre-built outreach email templates</CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                {[
                  "Resource Page Addition",
                  "Broken Link Building", 
                  "Guest Post Inquiry",
                  "Product Mention Request",
                  "Expert Roundup Contribution"
                ].map((template, index) => (
                  <div key={index} className="flex items-center justify-between p-3 rounded-lg bg-white/5">
                    <span className="font-medium">{template}</span>
                    <Button variant="outline" size="sm">Use</Button>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default LinkIntersect;