"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { 
  Search, 
  Plus, 
  Download, 
  Mail, 
  Eye, 
  ExternalLink, 
  TrendingUp,
  Target,
  Users,
  CheckCircle,
  Clock
} from "lucide-react";

const LinkBuilding = () => {
  const [selectedTab, setSelectedTab] = useState("backlinks");

  const backlinksData = {
    totalBacklinks: 15780,
    referringDomains: 2150,
    domainAuthority: 75,
    newLinks: 156,
    lostLinks: 23
  };

  const backlinks = [
    {
      sourceUrl: "https://marketingland.com/seo-tools-guide",
      targetUrl: "/tools/seo-audit",
      anchorText: "comprehensive SEO audit tool",
      domainAuthority: 82,
      status: "Active",
      firstSeen: "2024-01-10",
      type: "dofollow"
    },
    {
      sourceUrl: "https://searchengineland.com/marketing-tools",
      targetUrl: "/platform/overview", 
      anchorText: "marketing automation platform",
      domainAuthority: 89,
      status: "Active",
      firstSeen: "2024-01-08",
      type: "dofollow"
    },
    {
      sourceUrl: "https://contentmarketinginstitute.com/resources",
      targetUrl: "/blog/content-strategy-guide",
      anchorText: "content strategy best practices", 
      domainAuthority: 78,
      status: "Lost",
      firstSeen: "2024-01-05",
      type: "dofollow"
    }
  ];

  const linkOpportunities = [
    {
      domain: "digitalmarketingjournal.com",
      domainAuthority: 72,
      linksToCompetitor1: 5,
      linksToCompetitor2: 3,
      linksToYou: 0,
      opportunity: "High",
      contactEmail: "editor@digitalmarketingjournal.com"
    },
    {
      domain: "marketingprofs.com",
      domainAuthority: 84,
      linksToCompetitor1: 8,
      linksToCompetitor2: 2,
      linksToYou: 0,
      opportunity: "Very High",
      contactEmail: "content@marketingprofs.com"
    },
    {
      domain: "socialmediatoday.com",
      domainAuthority: 79,
      linksToCompetitor1: 3,
      linksToCompetitor2: 6,
      linksToYou: 0,
      opportunity: "Medium",
      contactEmail: "hello@socialmediatoday.com"
    }
  ];

  const outreachCampaigns = [
    {
      id: 1,
      name: "Guest Post Outreach Q1",
      prospects: 25,
      contacted: 18,
      negotiating: 6,
      acquired: 3,
      status: "active"
    },
    {
      id: 2,
      name: "Broken Link Building Campaign",
      prospects: 45,
      contacted: 32,
      negotiating: 8,
      acquired: 5,
      status: "active"
    },
    {
      id: 3,
      name: "Resource Page Outreach",
      prospects: 35,
      contacted: 35,
      negotiating: 4,
      acquired: 12,
      status: "completed"
    }
  ];

  const getStatusColor = (status: string) => {
    switch (status) {
      case "Active": return "bg-green-500/20 border-green-500/50 text-green-400";
      case "Lost": return "bg-red-500/20 border-red-500/50 text-red-400";
      case "New": return "bg-blue-500/20 border-blue-500/50 text-blue-400";
      default: return "bg-gray-500/20 border-gray-500/50 text-gray-400";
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

  const getCampaignStatusColor = (status: string) => {
    switch (status) {
      case "active": return "bg-green-500/20 border-green-500/50 text-green-400";
      case "completed": return "bg-blue-500/20 border-blue-500/50 text-blue-400";
      case "paused": return "bg-orange-500/20 border-orange-500/50 text-orange-400";
      default: return "bg-gray-500/20 border-gray-500/50 text-gray-400";
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page Header */}
      <div className="px-1">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <PageTitle subtitle="Discover, track, and manage link building opportunities to boost your domain authority">Link Building</PageTitle>
            <div className="mt-2 flex gap-2">
              <Button variant="outline" className="glass-button" asChild aria-label="Open Link Intersect">
                <a href="../LinkIntersect">Link Intersect</a>
              </Button>
              <Button variant="outline" className="glass-button" asChild aria-label="Open Outreach">
                <a href="../Outreach">Outreach</a>
              </Button>
            </div>
          </div>
          
          <div className="flex gap-2">
            <Button variant="outline" className="glass-button">
              <Download size={16} className="mr-2" />
              Export Report
            </Button>
            <Button className="bg-primary hover:bg-primary/90">
              <Plus size={16} className="mr-2" />
              New Campaign
            </Button>
          </div>
        </div>
      </div>

      <Tabs value={selectedTab} onValueChange={setSelectedTab} className="space-y-4" aria-label="Link Building sections">
        <TabsList className="glass-nav">
          <TabsTrigger value="backlinks" aria-label="Backlinks tab">Backlinks</TabsTrigger>
          <TabsTrigger value="opportunities" aria-label="Link opportunities tab">Link Opportunities</TabsTrigger>
          <TabsTrigger value="outreach" aria-label="Outreach workspace tab">Outreach Workspace</TabsTrigger>
        </TabsList>

        <TabsContent value="backlinks" className="space-y-4">
          {/* Summary Cards */}
          <div className="grid grid-cols-5 gap-4">
            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Total Backlinks</CardDescription>
                <CardTitle className="text-2xl font-bold">{backlinksData.totalBacklinks.toLocaleString()}</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-1 text-sm">
                  <TrendingUp size={14} className="text-green-400" />
                  <span className="text-green-400">+{backlinksData.newLinks}</span>
                  <span className="text-muted-foreground">this month</span>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Referring Domains</CardDescription>
                <CardTitle className="text-2xl font-bold">{backlinksData.referringDomains.toLocaleString()}</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-1 text-sm">
                  <TrendingUp size={14} className="text-green-400" />
                  <span className="text-green-400">+47</span>
                  <span className="text-muted-foreground">new domains</span>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Domain Authority</CardDescription>
                <CardTitle className="text-2xl font-bold">{backlinksData.domainAuthority}/100</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-1 text-sm">
                  <TrendingUp size={14} className="text-green-400" />
                  <span className="text-green-400">+2</span>
                  <span className="text-muted-foreground">this quarter</span>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardDescription>New Links</CardDescription>
                <CardTitle className="text-2xl font-bold text-green-400">{backlinksData.newLinks}</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-sm text-muted-foreground">Last 30 days</div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-2">
                <CardDescription>Lost Links</CardDescription>
                <CardTitle className="text-2xl font-bold text-red-400">{backlinksData.lostLinks}</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="text-sm text-muted-foreground">Last 30 days</div>
              </CardContent>
            </Card>
          </div>

          {/* Backlinks Table */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                Your Backlink Profile
                <div className="flex gap-2">
                  <div className="relative">
                    <Search aria-hidden size={16} className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground" />
                    <Input 
                      placeholder="Search backlinks..." 
                      className="pl-10 w-[200px] glass-button" 
                      aria-label="Search backlinks"
                    />
                  </div>
                </div>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left p-3 font-medium">Source URL</th>
                      <th className="text-left p-3 font-medium">Target URL</th>
                      <th className="text-left p-3 font-medium">Anchor Text</th>
                      <th className="text-left p-3 font-medium">DA</th>
                      <th className="text-left p-3 font-medium">Status</th>
                      <th className="text-left p-3 font-medium">First Seen</th>
                      <th className="text-left p-3 font-medium">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {backlinks.length === 0 && (
                      <tr>
                        <td colSpan={7} className="p-6 text-center text-sm text-muted-foreground">No backlinks found.</td>
                      </tr>
                    )}
                    {backlinks.map((link, index) => (
                      <tr key={index} className="border-b border-white/5 hover:bg-white/5">
                        <td className="p-3">
                          <div className="font-medium text-primary cursor-pointer hover:underline">
                            {link.sourceUrl.replace('https://', '')}
                          </div>
                          <Badge variant="outline" className="text-xs mt-1">
                            {link.type}
                          </Badge>
                        </td>
                        <td className="p-3">
                          <div className="text-sm text-muted-foreground">{link.targetUrl}</div>
                        </td>
                        <td className="p-3">
                          <div className="font-medium">{link.anchorText}</div>
                        </td>
                        <td className="p-3">
                          <Badge 
                            variant="outline" 
                            className={link.domainAuthority >= 80 ? "bg-green-500/20 border-green-500/50 text-green-400" : 
                                     link.domainAuthority >= 60 ? "bg-orange-500/20 border-orange-500/50 text-orange-400" : 
                                     "bg-red-500/20 border-red-500/50 text-red-400"}
                          >
                            {link.domainAuthority}
                          </Badge>
                        </td>
                        <td className="p-3">
                          <Badge variant="outline" className={getStatusColor(link.status)}>
                            {link.status}
                          </Badge>
                        </td>
                        <td className="p-3">
                          <div className="text-sm text-muted-foreground">{link.firstSeen}</div>
                        </td>
                        <td className="p-3">
                          <div className="flex gap-1">
                            <Button variant="ghost" size="sm" className="glass-button" aria-label={`Preview backlink ${link.sourceUrl}`}>
                              <Eye size={14} />
                            </Button>
                            <Button variant="ghost" size="sm" className="glass-button" aria-label={`Open ${link.sourceUrl}`}>
                              <ExternalLink size={14} />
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

        <TabsContent value="opportunities" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Target size={20} className="text-primary" />
                Link Intersect Analysis
              </CardTitle>
              <CardDescription>
                Domains that link to your competitors but not to you
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left p-3 font-medium">Referring Domain</th>
                      <th className="text-left p-3 font-medium">DA</th>
                      <th className="text-left p-3 font-medium">Links to Comp. 1</th>
                      <th className="text-left p-3 font-medium">Links to Comp. 2</th>
                      <th className="text-left p-3 font-medium">Links to You</th>
                      <th className="text-left p-3 font-medium">Opportunity</th>
                      <th className="text-left p-3 font-medium">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {linkOpportunities.length === 0 && (
                      <tr>
                        <td colSpan={7} className="p-6 text-center text-sm text-muted-foreground">No link opportunities found.</td>
                      </tr>
                    )}
                    {linkOpportunities.map((opportunity, index) => (
                      <tr key={index} className="border-b border-white/5 hover:bg-white/5">
                        <td className="p-3">
                          <div className="font-medium">{opportunity.domain}</div>
                          <div className="text-xs text-muted-foreground">{opportunity.contactEmail}</div>
                        </td>
                        <td className="p-3">
                          <Badge 
                            variant="outline" 
                            className={opportunity.domainAuthority >= 80 ? "bg-green-500/20 border-green-500/50 text-green-400" : 
                                     opportunity.domainAuthority >= 60 ? "bg-orange-500/20 border-orange-500/50 text-orange-400" : 
                                     "bg-red-500/20 border-red-500/50 text-red-400"}
                          >
                            {opportunity.domainAuthority}
                          </Badge>
                        </td>
                        <td className="p-3">
                          <span className="font-medium">{opportunity.linksToCompetitor1}</span>
                        </td>
                        <td className="p-3">
                          <span className="font-medium">{opportunity.linksToCompetitor2}</span>
                        </td>
                        <td className="p-3">
                          <span className="text-red-400 font-medium">{opportunity.linksToYou}</span>
                        </td>
                        <td className="p-3">
                          <Badge variant="outline" className={getOpportunityColor(opportunity.opportunity)}>
                            {opportunity.opportunity}
                          </Badge>
                        </td>
                        <td className="p-3">
                          <Button variant="outline" size="sm" className="glass-button" aria-label={`Add ${opportunity.domain} to outreach`}>
                            <Mail size={14} className="mr-1" />
                            Add to Outreach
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

        <TabsContent value="outreach" className="space-y-4">
          {/* Outreach Campaigns */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Users size={20} className="text-primary" />
                  Outreach Campaigns
                </div>
                <Button className="bg-primary hover:bg-primary/90">
                  <Plus size={16} className="mr-2" />
                  Create Campaign
                </Button>
              </CardTitle>
              <CardDescription>
                Manage your link building outreach campaigns and track progress
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {outreachCampaigns.length === 0 && (
                  <div className="text-sm text-muted-foreground">No campaigns yet.</div>
                )}
                {outreachCampaigns.map((campaign) => (
                  <div 
                    key={campaign.id}
                    className="flex items-center justify-between p-4 rounded-lg glass-button hover:bg-white/5 transition-colors"
                  >
                    <div className="flex-1">
                      <h4 className="font-medium">{campaign.name}</h4>
                      <div className="flex items-center gap-6 mt-2 text-sm text-muted-foreground">
                        <div className="flex items-center gap-1">
                          <Users size={14} />
                          <span>{campaign.prospects} prospects</span>
                        </div>
                        <div className="flex items-center gap-1">
                          <Mail size={14} />
                          <span>{campaign.contacted} contacted</span>
                        </div>
                        <div className="flex items-center gap-1">
                          <Clock size={14} />
                          <span>{campaign.negotiating} negotiating</span>
                        </div>
                        <div className="flex items-center gap-1">
                          <CheckCircle size={14} />
                          <span className="text-green-400">{campaign.acquired} links acquired</span>
                        </div>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <Badge variant="outline" className={getCampaignStatusColor(campaign.status)}>
                        {campaign.status}
                      </Badge>
                      <Button variant="ghost" size="sm" className="glass-button" aria-label={`View details for ${campaign.name}`}>
                        <Eye size={14} />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Email Templates */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Mail size={20} className="text-primary" />
                AI-Powered Email Templates
              </CardTitle>
              <CardDescription>
                Generate personalized outreach emails with AI assistance
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="p-4 rounded-lg glass-button hover:bg-white/5 transition-colors cursor-pointer">
                  <h4 className="font-medium mb-2">Guest Post Pitch</h4>
                  <p className="text-sm text-muted-foreground">Personalized guest posting outreach</p>
                </div>
                <div className="p-4 rounded-lg glass-button hover:bg-white/5 transition-colors cursor-pointer">
                  <h4 className="font-medium mb-2">Broken Link Building</h4>
                  <p className="text-sm text-muted-foreground">Report broken links and suggest alternatives</p>
                </div>
                <div className="p-4 rounded-lg glass-button hover:bg-white/5 transition-colors cursor-pointer">
                  <h4 className="font-medium mb-2">Resource Page Request</h4>
                  <p className="text-sm text-muted-foreground">Request inclusion in resource pages</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default LinkBuilding;