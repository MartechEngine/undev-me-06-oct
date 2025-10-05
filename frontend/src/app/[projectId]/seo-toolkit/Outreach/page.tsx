"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Mail, Send, Users, Calendar, Star, Plus, Eye } from "lucide-react";

const Outreach = () => {
  const [newProspect, setNewProspect] = useState({
    domain: "",
    email: "",
    name: "",
    campaign: ""
  });

  const campaigns = [
    {
      id: 1,
      name: "Guest Post Campaign Q1",
      type: "Guest Posting",
      prospects: 24,
      sent: 18,
      responses: 5,
      success: 2,
      status: "Active"
    },
    {
      id: 2,
      name: "Resource Page Outreach",
      type: "Resource Page",
      prospects: 31,
      sent: 31,
      responses: 8,
      success: 4,
      status: "Completed"
    },
    {
      id: 3,
      name: "Broken Link Building",
      type: "Broken Link",
      prospects: 15,
      sent: 12,
      responses: 3,
      success: 1,
      status: "Active"
    }
  ];

  const prospects = [
    {
      id: 1,
      domain: "marketingblog.com",
      name: "Sarah Johnson",
      email: "sarah@marketingblog.com",
      status: "Responded",
      campaign: "Guest Post Campaign Q1",
      domainAuthority: 78,
      lastContact: "2024-01-15",
      notes: "Interested in SEO topics, prefers 2000+ word articles"
    },
    {
      id: 2,
      domain: "techreview.net",
      name: "Mike Chen",
      email: "mike@techreview.net",
      status: "Sent",
      campaign: "Resource Page Outreach",
      domainAuthority: 65,
      lastContact: "2024-01-12",
      notes: "Runs monthly tool roundups"
    },
    {
      id: 3,
      domain: "industry-news.com",
      name: "Emma Davis",
      email: "emma@industry-news.com",
      status: "Success",
      campaign: "Broken Link Building",
      domainAuthority: 72,
      lastContact: "2024-01-10",
      notes: "Published our article, great relationship"
    }
  ];

  const templates = [
    {
      id: 1,
      name: "Guest Post Inquiry",
      subject: "Guest Post Contribution for {{domain}}",
      type: "Guest Posting",
      responseRate: "12%",
      content: `Hi {{name}},

I hope this email finds you well. I'm reaching out because I'm a big fan of {{domain}} and the quality content you publish.

I'd love to contribute a guest post to your site. I specialize in {{expertise}} and have written for publications like {{publications}}.

Here are a few topic ideas that would be valuable for your audience:
- {{topic1}}
- {{topic2}} 
- {{topic3}}

Would you be interested in a contribution? I can send you a full outline for any topic that interests you.

Best regards,
{{signature}}`
    },
    {
      id: 2,
      name: "Resource Page Addition",
      subject: "Resource suggestion for {{page_title}}",
      type: "Resource Page",
      responseRate: "8%",
      content: `Hi {{name}},

I came across your excellent resource page at {{page_url}} and found it incredibly useful.

I noticed you have a section on {{section}} and thought you might be interested in adding our {{resource_type}}: {{resource_url}}

{{brief_description}}

It's completely free and I think your audience would find it valuable. Would you consider adding it to your resource list?

Thank you for your time!

Best,
{{signature}}`
    }
  ];

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'Success': return 'default';
      case 'Responded': return 'secondary';
      case 'Sent': return 'outline';
      case 'Active': return 'default';
      case 'Completed': return 'secondary';
      default: return 'outline';
    }
  };

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div>
        <PageTitle subtitle="Manage your link building outreach campaigns and prospects">Outreach Management</PageTitle>
      </div>

      {/* Quick Stats */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <Card>
          <CardContent className="p-6 text-center">
            <div className="text-3xl font-bold text-primary">70</div>
            <div className="text-sm text-muted-foreground">Total Prospects</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6 text-center">
            <div className="text-3xl font-bold text-yellow-400">61</div>
            <div className="text-sm text-muted-foreground">Emails Sent</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6 text-center">
            <div className="text-3xl font-bold text-green-400">16</div>
            <div className="text-sm text-muted-foreground">Responses</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-6 text-center">
            <div className="text-3xl font-bold text-primary">7</div>
            <div className="text-sm text-muted-foreground">Successful</div>
          </CardContent>
        </Card>
      </div>

      <Tabs defaultValue="campaigns" className="space-y-6">
        <TabsList className="glass-nav grid w-full grid-cols-4">
          <TabsTrigger value="campaigns">Campaigns</TabsTrigger>
          <TabsTrigger value="prospects">Prospects</TabsTrigger>
          <TabsTrigger value="templates">Templates</TabsTrigger>
          <TabsTrigger value="analytics">Analytics</TabsTrigger>
        </TabsList>

        <TabsContent value="campaigns" className="space-y-6">
          <div className="flex justify-between items-center">
            <div>
              <h2 className="text-xl font-semibold">Outreach Campaigns</h2>
              <p className="text-muted-foreground">Manage your link building campaigns</p>
            </div>
            <Dialog>
              <DialogTrigger asChild>
                <Button className="gradient-primary">
                  <Plus className="h-4 w-4 mr-2" />
                  New Campaign
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Create New Campaign</DialogTitle>
                  <DialogDescription>Set up a new outreach campaign</DialogDescription>
                </DialogHeader>
                <div className="space-y-4">
                  <Input placeholder="Campaign name..." />
                  <Select>
                    <SelectTrigger>
                      <SelectValue placeholder="Campaign type" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="guest-posting">Guest Posting</SelectItem>
                      <SelectItem value="resource-page">Resource Page</SelectItem>
                      <SelectItem value="broken-link">Broken Link Building</SelectItem>
                      <SelectItem value="product-mention">Product Mention</SelectItem>
                    </SelectContent>
                  </Select>
                  <Textarea placeholder="Campaign description..." />
                  <Button className="w-full">Create Campaign</Button>
                </div>
              </DialogContent>
            </Dialog>
          </div>

          <div className="grid gap-6">
            {campaigns.map((campaign) => (
              <Card key={campaign.id}>
                <CardContent className="p-6">
                  <div className="flex items-center justify-between mb-4">
                    <div>
                      <h3 className="font-semibold text-lg">{campaign.name}</h3>
                      <p className="text-sm text-muted-foreground">{campaign.type}</p>
                    </div>
                    <Badge variant={getStatusColor(campaign.status)}>
                      {campaign.status}
                    </Badge>
                  </div>
                  
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
                    <div className="text-center">
                      <div className="text-2xl font-bold">{campaign.prospects}</div>
                      <div className="text-xs text-muted-foreground">Prospects</div>
                    </div>
                    <div className="text-center">
                      <div className="text-2xl font-bold text-yellow-400">{campaign.sent}</div>
                      <div className="text-xs text-muted-foreground">Sent</div>
                    </div>
                    <div className="text-center">
                      <div className="text-2xl font-bold text-green-400">{campaign.responses}</div>
                      <div className="text-xs text-muted-foreground">Responses</div>
                    </div>
                    <div className="text-center">
                      <div className="text-2xl font-bold text-primary">{campaign.success}</div>
                      <div className="text-xs text-muted-foreground">Success</div>
                    </div>
                  </div>
                  
                  <div className="flex gap-2">
                    <Button variant="outline" size="sm">
                      <Eye className="h-3 w-3 mr-1" />
                      View Details
                    </Button>
                    <Button variant="outline" size="sm">
                      <Send className="h-3 w-3 mr-1" />
                      Send Emails
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>

        <TabsContent value="prospects" className="space-y-6">
          <div className="flex justify-between items-center">
            <div>
              <h2 className="text-xl font-semibold">Prospect Management</h2>
              <p className="text-muted-foreground">Track your outreach prospects</p>
            </div>
            <Dialog>
              <DialogTrigger asChild>
                <Button className="gradient-primary">
                  <Plus className="h-4 w-4 mr-2" />
                  Add Prospect
                </Button>
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Add New Prospect</DialogTitle>
                  <DialogDescription>Add a new prospect to your outreach list</DialogDescription>
                </DialogHeader>
                <div className="space-y-4">
                  <Input 
                    placeholder="Domain..."
                    value={newProspect.domain}
                    onChange={(e) => setNewProspect({...newProspect, domain: e.target.value})}
                  />
                  <Input 
                    placeholder="Contact name..."
                    value={newProspect.name}
                    onChange={(e) => setNewProspect({...newProspect, name: e.target.value})}
                  />
                  <Input 
                    placeholder="Email address..."
                    value={newProspect.email}
                    onChange={(e) => setNewProspect({...newProspect, email: e.target.value})}
                  />
                  <Select value={newProspect.campaign} onValueChange={(value) => setNewProspect({...newProspect, campaign: value})}>
                    <SelectTrigger>
                      <SelectValue placeholder="Select campaign" />
                    </SelectTrigger>
                    <SelectContent>
                      {campaigns.map((campaign) => (
                        <SelectItem key={campaign.id} value={campaign.name}>{campaign.name}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                  <Button className="w-full">Add Prospect</Button>
                </div>
              </DialogContent>
            </Dialog>
          </div>

          <Card>
            <CardContent className="p-6">
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left py-3 px-4">Contact</th>
                      <th className="text-left py-3 px-4">Domain</th>
                      <th className="text-left py-3 px-4">DA</th>
                      <th className="text-left py-3 px-4">Campaign</th>
                      <th className="text-left py-3 px-4">Status</th>
                      <th className="text-left py-3 px-4">Last Contact</th>
                      <th className="text-left py-3 px-4">Actions</th>
                    </tr>
                  </thead>
                  <tbody>
                    {prospects.map((prospect) => (
                      <tr key={prospect.id} className="border-b border-white/5">
                        <td className="py-3 px-4">
                          <div>
                            <div className="font-medium">{prospect.name}</div>
                            <div className="text-sm text-muted-foreground">{prospect.email}</div>
                          </div>
                        </td>
                        <td className="py-3 px-4">{prospect.domain}</td>
                        <td className="py-3 px-4">
                          <Badge variant={prospect.domainAuthority >= 70 ? 'default' : 'secondary'}>
                            {prospect.domainAuthority}
                          </Badge>
                        </td>
                        <td className="py-3 px-4 text-sm">{prospect.campaign}</td>
                        <td className="py-3 px-4">
                          <Badge variant={getStatusColor(prospect.status)}>
                            {prospect.status}
                          </Badge>
                        </td>
                        <td className="py-3 px-4 text-sm text-muted-foreground">{prospect.lastContact}</td>
                        <td className="py-3 px-4">
                          <Button variant="outline" size="sm">
                            <Mail className="h-3 w-3 mr-1" />
                            Contact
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

        <TabsContent value="templates" className="space-y-6">
          <div className="flex justify-between items-center">
            <div>
              <h2 className="text-xl font-semibold">Email Templates</h2>
              <p className="text-muted-foreground">Manage your outreach email templates</p>
            </div>
            <Button className="gradient-primary">
              <Plus className="h-4 w-4 mr-2" />
              New Template
            </Button>
          </div>

          <div className="grid gap-6">
            {templates.map((template) => (
              <Card key={template.id}>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle className="flex items-center gap-2">
                        <Mail className="h-5 w-5" />
                        {template.name}
                      </CardTitle>
                      <CardDescription>{template.type} • Response Rate: {template.responseRate}</CardDescription>
                    </div>
                    <div className="flex items-center gap-2">
                      <Star className="h-4 w-4 text-yellow-400" />
                      <span className="text-sm">{template.responseRate}</span>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="mb-4">
                    <div className="text-sm font-medium mb-2">Subject: {template.subject}</div>
                    <div className="text-sm text-muted-foreground bg-white/5 p-3 rounded whitespace-pre-wrap">
                      {template.content.slice(0, 200)}...
                    </div>
                  </div>
                  <div className="flex gap-2">
                    <Button variant="outline" size="sm">
                      <Eye className="h-3 w-3 mr-1" />
                      Preview
                    </Button>
                    <Button variant="outline" size="sm">Edit</Button>
                    <Button variant="outline" size="sm">Use Template</Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>

        <TabsContent value="analytics" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Campaign Performance</CardTitle>
                <CardDescription>Success rates by campaign type</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {[
                  { type: "Guest Posting", sent: 42, responses: 8, success: 3, rate: "19%" },
                  { type: "Resource Page", sent: 31, responses: 8, success: 4, rate: "26%" },
                  { type: "Broken Link", sent: 15, responses: 3, success: 1, rate: "20%" }
                ].map((stat, index) => (
                  <div key={index} className="flex items-center justify-between p-3 rounded-lg bg-white/5">
                    <div>
                      <div className="font-medium">{stat.type}</div>
                      <div className="text-sm text-muted-foreground">
                        {stat.sent} sent • {stat.responses} responses • {stat.success} success
                      </div>
                    </div>
                    <Badge variant="default">{stat.rate}</Badge>
                  </div>
                ))}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Monthly Progress</CardTitle>
                <CardDescription>Outreach activity over time</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="text-center py-12 text-muted-foreground">
                  <Calendar className="h-12 w-12 mx-auto mb-4 opacity-50" />
                  <p>Analytics dashboard coming soon</p>
                  <p className="text-sm mt-2">Track your outreach performance over time</p>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default Outreach;