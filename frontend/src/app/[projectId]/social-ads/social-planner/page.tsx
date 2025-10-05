"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Calendar, Grid3X3, Plus, Sparkles, BarChart3, Clock, Share2, Edit, MoreHorizontal } from "lucide-react";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu";
import Image from "next/image";

const SocialPlanner = () => {
  const [viewMode, setViewMode] = useState<"calendar" | "grid">("calendar");
  const [_selectedMonth, _setSelectedMonth] = useState("january");

  const mockCampaigns = [
    {
      id: "1",
      name: "Q1 Product Launch",
      status: "active",
      platforms: ["linkedin", "twitter", "facebook"],
      posts: 12,
      scheduled: 8,
      published: 4
    },
    {
      id: "2", 
      name: "SEO Content Series",
      status: "draft",
      platforms: ["linkedin", "twitter"],
      posts: 6,
      scheduled: 3,
      published: 3
    }
  ];

  const mockPosts = [
    {
      id: "1",
      title: "New Product Feature Announcement",
      platform: "linkedin",
      status: "scheduled",
      scheduledFor: "2024-01-20T10:00:00",
      content: "Exciting news! We're launching our new AI-powered content optimization feature...",
      image: "/assets/13e887c8-8120-4c46-921b-a884bbc48493.png",
      engagement: { likes: 45, comments: 12, shares: 8 },
      campaignId: "1"
    },
    {
      id: "2",
      title: "SEO Tips Thread",
      platform: "twitter", 
      status: "published",
      publishedAt: "2024-01-18T14:30:00",
      content: "🧵 10 SEO tips that will transform your content strategy in 2024...",
      engagement: { likes: 128, comments: 24, shares: 45 },
      campaignId: "2"
    },
    {
      id: "3",
      title: "Behind the Scenes",
      platform: "instagram",
      status: "draft",
      content: "Take a look behind the scenes of our AI development process...",
      image: "/assets/5ec3f8f5-d5fa-43a6-bc6d-2e84759d406a.png",
      campaignId: "1"
    }
  ];

  const getPlatformIcon = (platform: string) => {
    const icons: Record<string, string> = {
      linkedin: "🔗",
      twitter: "🐦", 
      facebook: "👥",
      instagram: "📸"
    };
    return icons[platform] || "📱";
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case "published": return "default";
      case "scheduled": return "secondary";
      case "draft": return "outline";
      default: return "outline";
    }
  };

  const calendarDays = Array.from({ length: 31 }, (_, i) => i + 1);

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <PageTitle subtitle="Plan, schedule, and manage your social media content calendar">
            Social Planner
          </PageTitle>
          <p className="text-muted-foreground mt-2">
            Plan, schedule, and manage your social media content calendar
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild aria-label="Export to Reporting">
            <a href="../reporting">Export to Reporting</a>
          </Button>
          <Button variant="outline">
            <Sparkles className="h-4 w-4 mr-2" />
            AI Suggestions
          </Button>
          <Button>
            <Plus className="h-4 w-4 mr-2" />
            Create Campaign
          </Button>
        </div>
      </div>

      <Tabs defaultValue="calendar" className="space-y-6">
        <div className="flex items-center justify-between">
          <TabsList className="glass-nav">
            <TabsTrigger value="calendar">Calendar View</TabsTrigger>
            <TabsTrigger value="campaigns">Campaigns</TabsTrigger>
            <TabsTrigger value="analytics">Analytics</TabsTrigger>
          </TabsList>

          <div className="flex items-center gap-2">
            <Button
              variant={viewMode === "calendar" ? "default" : "outline"}
              size="sm"
              onClick={() => setViewMode("calendar")}
            >
              <Calendar className="h-4 w-4" />
            </Button>
            <Button
              variant={viewMode === "grid" ? "default" : "outline"}
              size="sm"
              onClick={() => setViewMode("grid")}
            >
              <Grid3X3 className="h-4 w-4" />
            </Button>
          </div>
        </div>

        <TabsContent value="calendar" className="space-y-6">
          {viewMode === "calendar" ? (
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle>January 2024</CardTitle>
                  <div className="flex items-center gap-2">
                    <Button variant="outline" size="sm">&lt;</Button>
                    <Button variant="outline" size="sm">&gt;</Button>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-7 gap-2 mb-4">
                  {["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"].map((day) => (
                    <div key={day} className="text-center text-sm font-medium text-muted-foreground py-2">
                      {day}
                    </div>
                  ))}
                </div>
                
                <div className="grid grid-cols-7 gap-2">
                  {calendarDays.map((day) => {
                    const hasPost = [5, 12, 18, 25].includes(day);
                    const isToday = day === 18;
                    
                    return (
                      <div 
                        key={day}
                        className={`
                          min-h-[100px] p-2 border rounded-lg transition-colors cursor-pointer
                          ${isToday ? 'border-primary bg-primary/5' : 'border-border hover:bg-accent/50'}
                        `}
                      >
                        <div className="text-sm font-medium mb-1">{day}</div>
                        {hasPost && (
                          <div className="space-y-1">
                            <div className="text-xs bg-blue-500/20 text-blue-400 px-2 py-1 rounded truncate">
                              🔗 Product Launch
                            </div>
                            {day === 18 && (
                              <div className="text-xs bg-purple-500/20 text-purple-400 px-2 py-1 rounded truncate">
                                🐦 SEO Thread
                              </div>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </CardContent>
            </Card>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {mockPosts.map((post) => (
                <Card key={post.id}>
                  <div className="aspect-video relative bg-muted/20 rounded-t-lg overflow-hidden">
                    {post.image ? (
                      <Image
                        src={post.image}
                        alt={post.title}
                        fill
                        sizes="(max-width: 768px) 100vw, (max-width: 1200px) 50vw, 33vw"
                        className="object-cover"
                      />
                    ) : (
                      <div className="w-full h-full flex items-center justify-center">
                        <div className="text-4xl">{getPlatformIcon(post.platform)}</div>
                      </div>
                    )}
                    
                    <div className="absolute top-2 left-2 flex gap-2">
                      <Badge variant={getStatusColor(post.status)} className="capitalize">
                        {post.status}
                      </Badge>
                      <Badge variant="outline">
                        {getPlatformIcon(post.platform)} {post.platform}
                      </Badge>
                    </div>

                    <DropdownMenu>
                      <DropdownMenuTrigger asChild>
                        <Button 
                          size="sm" 
                          variant="secondary" 
                          className="absolute top-2 right-2 h-8 w-8 p-0"
                        >
                          <MoreHorizontal className="h-4 w-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent>
                        <DropdownMenuItem>
                          <Edit className="h-4 w-4 mr-2" />
                          Edit Post
                        </DropdownMenuItem>
                        <DropdownMenuItem>
                          <Clock className="h-4 w-4 mr-2" />
                          Reschedule
                        </DropdownMenuItem>
                        <DropdownMenuItem>
                          <Share2 className="h-4 w-4 mr-2" />
                          Duplicate
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>

                  <CardContent className="p-4">
                    <h3 className="font-medium text-sm mb-2 line-clamp-1">{post.title}</h3>
                    <p className="text-xs text-muted-foreground mb-3 line-clamp-2">{post.content}</p>
                    
                    {post.status === "published" && post.engagement && (
                      <div className="flex items-center gap-4 text-xs text-muted-foreground mb-3">
                        <span>👍 {post.engagement.likes}</span>
                        <span>💬 {post.engagement.comments}</span>
                        <span>🔄 {post.engagement.shares}</span>
                      </div>
                    )}

                    <div className="flex items-center justify-between text-xs text-muted-foreground">
                      <span>
                        {post.status === "scheduled" ? "Scheduled for" : "Published"}: {
                          post.status === "scheduled" 
                            ? new Date(post.scheduledFor!).toLocaleDateString()
                            : post.publishedAt 
                              ? new Date(post.publishedAt).toLocaleDateString()
                              : "Draft"
                        }
                      </span>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </TabsContent>

        <TabsContent value="campaigns" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {mockCampaigns.map((campaign) => (
              <Card key={campaign.id}>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-lg">{campaign.name}</CardTitle>
                    <Badge variant={campaign.status === "active" ? "default" : "outline"}>
                      {campaign.status}
                    </Badge>
                  </div>
                  <CardDescription>
                    {campaign.platforms.length} platforms • {campaign.posts} posts
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="flex items-center gap-2">
                    {campaign.platforms.map((platform) => (
                      <Badge key={platform} variant="secondary" className="text-xs">
                        {getPlatformIcon(platform)} {platform}
                      </Badge>
                    ))}
                  </div>

                  <div className="grid grid-cols-3 gap-4 text-center">
                    <div>
                      <div className="text-2xl font-bold text-blue-400">{campaign.scheduled}</div>
                      <div className="text-xs text-muted-foreground">Scheduled</div>
                    </div>
                    <div>
                      <div className="text-2xl font-bold text-green-400">{campaign.published}</div>
                      <div className="text-xs text-muted-foreground">Published</div>
                    </div>
                    <div>
                      <div className="text-2xl font-bold text-orange-400">{campaign.posts - campaign.scheduled - campaign.published}</div>
                      <div className="text-xs text-muted-foreground">Drafts</div>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <Button size="sm" variant="outline" className="flex-1">
                      <Edit className="h-4 w-4 mr-2" />
                      Edit Campaign
                    </Button>
                    <Button size="sm" variant="outline" className="flex-1">
                      <BarChart3 className="h-4 w-4 mr-2" />
                      View Analytics
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>

        <TabsContent value="analytics" className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Total Engagement</CardTitle>
                <BarChart3 className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">12,459</div>
                <p className="text-xs text-muted-foreground">+20.1% from last month</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Posts Published</CardTitle>
                <Share2 className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">47</div>
                <p className="text-xs text-muted-foreground">+12% from last month</p>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                <CardTitle className="text-sm font-medium">Avg. Engagement Rate</CardTitle>
                <Sparkles className="h-4 w-4 text-muted-foreground" />
              </CardHeader>
              <CardContent>
                <div className="text-2xl font-bold">4.2%</div>
                <p className="text-xs text-muted-foreground">+0.8% from last month</p>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Top Performing Posts</CardTitle>
              <CardDescription>Your most engaging content this month</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {mockPosts.filter(p => p.status === "published").map((post) => (
                  <div key={post.id} className="flex items-center gap-4 p-4 rounded-lg border">
                    <div className="w-12 h-12 rounded-lg bg-muted/20 flex items-center justify-center flex-shrink-0 overflow-hidden">
                      {post.image ? (
                        <Image
                          src={post.image}
                          alt={post.title}
                          width={48}
                          height={48}
                          className="w-full h-full object-cover rounded-lg"
                        />
                      ) : (
                        <div className="text-xl">{getPlatformIcon(post.platform)}</div>
                      )}
                    </div>

                    <div className="flex-1 min-w-0">
                      <h3 className="font-medium truncate">{post.title}</h3>
                      <div className="flex items-center gap-2 text-sm text-muted-foreground">
                        <Badge variant="outline" className="text-xs">
                          {getPlatformIcon(post.platform)} {post.platform}
                        </Badge>
                        <span>{new Date(post.publishedAt!).toLocaleDateString()}</span>
                      </div>
                    </div>

                    {post.engagement && (
                      <div className="flex items-center gap-4 text-sm">
                        <span className="text-green-400">👍 {post.engagement.likes}</span>
                        <span className="text-blue-400">💬 {post.engagement.comments}</span>
                        <span className="text-purple-400">🔄 {post.engagement.shares}</span>
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default SocialPlanner;