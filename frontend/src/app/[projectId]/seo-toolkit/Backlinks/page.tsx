"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Link, ExternalLink, TrendingUp, AlertTriangle, Shield, Download } from "lucide-react";

const Backlinks = () => {
  const [filterDomain, setFilterDomain] = useState("");
  const [filterType, setFilterType] = useState("all");

  const backlinkMetrics = [
    {
      title: "Total Backlinks",
      value: "2,847",
      change: "+12%",
      icon: <Link className="h-4 w-4" />
    },
    {
      title: "Referring Domains",
      value: "156",
      change: "+8%", 
      icon: <ExternalLink className="h-4 w-4" />
    },
    {
      title: "Domain Authority Avg",
      value: "67",
      change: "+3%",
      icon: <TrendingUp className="h-4 w-4" />
    },
    {
      title: "Toxic Links",
      value: "23",
      change: "-5%",
      icon: <AlertTriangle className="h-4 w-4" />
    }
  ];

  const backlinks = [
    {
      sourceUrl: "https://marketingblog.com/seo-guide",
      targetUrl: "yoursite.com/blog/seo-tips",
      anchorText: "SEO best practices",
      domainAuthority: 78,
      linkType: "Dofollow",
      firstSeen: "2024-01-15",
      status: "Active",
      toxic: false
    },
    {
      sourceUrl: "https://techreview.net/tools-review",
      targetUrl: "yoursite.com/tools",
      anchorText: "marketing tools",
      domainAuthority: 65,
      linkType: "Dofollow",
      firstSeen: "2024-01-10",
      status: "Active",
      toxic: false
    },
    {
      sourceUrl: "https://spammy-site.org/random-page",
      targetUrl: "yoursite.com/home",
      anchorText: "click here",
      domainAuthority: 12,
      linkType: "Dofollow",
      firstSeen: "2024-01-05",
      status: "Active",
      toxic: true
    },
    {
      sourceUrl: "https://industry-news.com/market-trends",
      targetUrl: "yoursite.com/blog/trends-2024",
      anchorText: "market analysis",
      domainAuthority: 72,
      linkType: "Dofollow",
      firstSeen: "2024-01-12",
      status: "Lost",
      toxic: false
    }
  ];

  const referringDomains = [
    {
      domain: "marketingblog.com",
      domainAuthority: 78,
      backlinks: 15,
      firstLink: "2023-11-20",
      lastLink: "2024-01-15",
      linkGrowth: "+3"
    },
    {
      domain: "techreview.net",
      domainAuthority: 65,
      backlinks: 8,
      firstLink: "2023-12-05",
      lastLink: "2024-01-10",
      linkGrowth: "+2"
    },
    {
      domain: "industry-news.com",
      domainAuthority: 72,
      backlinks: 12,
      firstLink: "2023-10-15",
      lastLink: "2024-01-12",
      linkGrowth: "+1"
    }
  ];

  const anchorTexts = [
    { anchor: "SEO best practices", links: 45, percentage: 15.8 },
    { anchor: "marketing tools", links: 32, percentage: 11.2 },
    { anchor: "yoursite.com", links: 28, percentage: 9.8 },
    { anchor: "digital marketing", links: 24, percentage: 8.4 },
    { anchor: "market analysis", links: 18, percentage: 6.3 }
  ];

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div>
        <PageTitle subtitle="Monitor and analyze your website's backlink profile">Backlinks</PageTitle>
        <div className="mt-2 flex gap-2">
          <Button variant="outline" className="glass-button" asChild aria-label="Open Link Intersect">
            <a href="../LinkIntersect">Link Intersect</a>
          </Button>
          <Button variant="outline" className="glass-button" asChild aria-label="Open Outreach">
            <a href="../Outreach">Outreach</a>
          </Button>
        </div>
      </div>

      {/* Backlink Metrics */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {backlinkMetrics.length === 0 && (
          <Card className="glass-card border-white/10 p-6">
            <p className="text-sm text-muted-foreground">No metrics available.</p>
          </Card>
        )}
        {backlinkMetrics.map((metric, index) => (
          <Card key={index} className="glass-card border-white/10">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm text-muted-foreground">{metric.title}</p>
                  <p className="text-2xl font-bold">{metric.value}</p>
                  <div className="flex items-center mt-1">
                    <TrendingUp className="h-3 w-3 text-green-400 mr-1" />
                    <span className="text-xs text-green-400">{metric.change}</span>
                  </div>
                </div>
                <div className="p-2 rounded-lg bg-primary/20 text-primary">
                  {metric.icon}
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Filters */}
      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Link className="h-5 w-5" />
            Backlink Analysis
          </CardTitle>
          <CardDescription>
            Filter and analyze your backlink portfolio
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Input
              placeholder="Filter by domain..."
              value={filterDomain}
              onChange={(e) => setFilterDomain(e.target.value)}
              aria-label="Filter by domain"
            />
            <Select value={filterType} onValueChange={setFilterType}>
              <SelectTrigger aria-label="Filter by link type">
                <SelectValue placeholder="Link Type" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Links</SelectItem>
                <SelectItem value="dofollow">Dofollow</SelectItem>
                <SelectItem value="nofollow">Nofollow</SelectItem>
                <SelectItem value="toxic">Toxic Links</SelectItem>
              </SelectContent>
            </Select>
            <Button variant="outline" aria-label="Open disavow tool">
              <Shield className="h-4 w-4 mr-2" />
              Disavow Tool
            </Button>
            <Button variant="outline" aria-label="Export backlinks data">
              <Download className="h-4 w-4 mr-2" />
              Export Data
            </Button>
          </div>
        </CardContent>
      </Card>

      <Tabs defaultValue="backlinks" className="space-y-6" aria-label="Backlinks tabs">
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="backlinks" aria-label="All Backlinks tab">All Backlinks</TabsTrigger>
          <TabsTrigger value="domains" aria-label="Referring Domains tab">Referring Domains</TabsTrigger>
          <TabsTrigger value="anchors" aria-label="Anchor Texts tab">Anchor Texts</TabsTrigger>
          <TabsTrigger value="lost" aria-label="Lost Links tab">Lost Links</TabsTrigger>
        </TabsList>

        <TabsContent value="backlinks" className="space-y-6" aria-label="All Backlinks content">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Backlink Portfolio</CardTitle>
              <CardDescription>Complete list of all backlinks pointing to your site</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left py-3 px-4">Source URL</th>
                      <th className="text-left py-3 px-4">Target URL</th>
                      <th className="text-left py-3 px-4">Anchor Text</th>
                      <th className="text-left py-3 px-4">DA</th>
                      <th className="text-left py-3 px-4">Type</th>
                      <th className="text-left py-3 px-4">Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {backlinks.length === 0 && (
                      <tr>
                        <td colSpan={6} className="py-6 text-center text-sm text-muted-foreground">No backlinks found.</td>
                      </tr>
                    )}
                    {backlinks.map((link, index) => (
                      <tr key={index} className="border-b border-white/5">
                        <td className="py-3 px-4">
                          <div className="flex items-center gap-2">
                            <a href={link.sourceUrl} target="_blank" rel="noopener noreferrer" 
                               className="text-primary hover:underline text-sm truncate max-w-[200px]">
                              {link.sourceUrl}
                            </a>
                            {link.toxic && <AlertTriangle className="h-3 w-3 text-red-400" />}
                          </div>
                        </td>
                        <td className="py-3 px-4 text-sm text-muted-foreground truncate max-w-[150px]">
                          {link.targetUrl}
                        </td>
                        <td className="py-3 px-4">
                          <span className="text-sm font-medium">{link.anchorText}</span>
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant={link.domainAuthority >= 70 ? 'default' : link.domainAuthority >= 40 ? 'secondary' : 'destructive'}>
                            {link.domainAuthority}
                          </Badge>
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant={link.linkType === 'Dofollow' ? 'default' : 'secondary'}>
                            {link.linkType}
                          </Badge>
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant={
                            link.status === 'Active' ? 'default' : 
                            link.status === 'Lost' ? 'destructive' : 'secondary'
                          }>
                            {link.status}
                          </Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="domains" className="space-y-6" aria-label="Referring Domains content">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Referring Domains</CardTitle>
              <CardDescription>Unique domains linking to your website</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left py-3 px-4">Domain</th>
                      <th className="text-left py-3 px-4">Domain Authority</th>
                      <th className="text-left py-3 px-4">Backlinks</th>
                      <th className="text-left py-3 px-4">First Link</th>
                      <th className="text-left py-3 px-4">Last Link</th>
                      <th className="text-left py-3 px-4">Growth</th>
                    </tr>
                  </thead>
                  <tbody>
                    {referringDomains.length === 0 && (
                      <tr>
                        <td colSpan={6} className="py-6 text-center text-sm text-muted-foreground">No referring domains.</td>
                      </tr>
                    )}
                    {referringDomains.map((domain, index) => (
                      <tr key={index} className="border-b border-white/5">
                        <td className="py-3 px-4 font-medium">{domain.domain}</td>
                        <td className="py-3 px-4">
                          <Badge variant={domain.domainAuthority >= 70 ? 'default' : domain.domainAuthority >= 40 ? 'secondary' : 'destructive'}>
                            {domain.domainAuthority}
                          </Badge>
                        </td>
                        <td className="py-3 px-4">{domain.backlinks}</td>
                        <td className="py-3 px-4 text-sm text-muted-foreground">{domain.firstLink}</td>
                        <td className="py-3 px-4 text-sm text-muted-foreground">{domain.lastLink}</td>
                        <td className="py-3 px-4">
                          <Badge variant="default">+{domain.linkGrowth}</Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="anchors" className="space-y-6" aria-label="Anchor Texts content">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Anchor Text Distribution</CardTitle>
              <CardDescription>Most common anchor texts used in backlinks</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {anchorTexts.length === 0 && (
                  <div className="text-sm text-muted-foreground">No anchor texts found.</div>
                )}
                {anchorTexts.map((anchor, index) => (
                  <div key={index} className="flex items-center justify-between p-3 rounded-lg bg-white/5">
                    <div className="flex-1">
                      <div className="font-medium">{anchor.anchor}</div>
                      <div className="text-sm text-muted-foreground">{anchor.links} backlinks</div>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="text-sm text-muted-foreground">{anchor.percentage}%</div>
                      <div className="w-24 bg-white/10 rounded-full h-2">
                        <div 
                          className="bg-primary h-2 rounded-full" 
                          style={{ width: `${anchor.percentage * 5}%` }}
                        ></div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="lost" className="space-y-6">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Lost Links</CardTitle>
              <CardDescription>Backlinks that were recently lost or removed</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="text-center py-12 text-muted-foreground">
                <AlertTriangle className="h-12 w-12 mx-auto mb-4 opacity-50" />
                <p>No recently lost links detected</p>
                <p className="text-sm mt-2">We'll notify you when links are lost</p>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default Backlinks;