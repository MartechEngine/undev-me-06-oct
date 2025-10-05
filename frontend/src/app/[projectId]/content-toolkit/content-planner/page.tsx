"use client";

import React, { useMemo, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { 
  Calendar,
  Plus,
  Eye,
  Edit,
  Trash2,
  Target,
  TrendingUp,
  Lightbulb,
  BarChart3
} from "lucide-react";
import { useRouteParams } from "@/lib/useRouteParams";
import { useListPlanItems, useCreatePlanItem } from "@/hooks/useApi";

const ContentPlanner = () => {
  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = useMemo(() => Number(projectId), [projectId]);
  const [selectedDate, setSelectedDate] = useState(new Date());
  const [viewMode, setViewMode] = useState<"month" | "week" | "day">("month");
  const { data: planItems } = useListPlanItems({ project_id: projectIdNum });
  const createPlanItem = useCreatePlanItem();
  const [newTitle, setNewTitle] = useState("");
  const [newType, setNewType] = useState("Blog Post");

  const contentStatus = {
    draft: "bg-gray-500/20 border-gray-500/50 text-gray-400",
    inReview: "bg-yellow-500/20 border-yellow-500/50 text-yellow-400", 
    scheduled: "bg-blue-500/20 border-blue-500/50 text-blue-400",
    published: "bg-green-500/20 border-green-500/50 text-green-400"
  };

  const scheduledContent = (planItems || []).map((p) => ({
    id: p.id,
    title: p.title,
    type: p.content_type,
    status: p.status || "draft",
    date: (p.scheduled_date || p.due_date || p.created_at || "").slice(0, 10),
    author: "—",
    metrics: {},
    tags: [] as string[],
  }));

  const unscheduledIdeas = [
    {
      id: 1,
      title: "Voice Search Optimization Guide",
      priority: "high",
      source: "AI Suggested",
      opportunity: "High search volume, low competition",
      estimatedTraffic: "5,200 monthly visits"
    },
    {
      id: 2,
      title: "Core Web Vitals Tutorial", 
      priority: "medium",
      source: "Competitor Gap",
      opportunity: "Competitors missing this topic",
      estimatedTraffic: "3,100 monthly visits"
    },
    {
      id: 3,
      title: "E-commerce SEO Mistakes",
      priority: "high",
      source: "Trending Topic",
      opportunity: "Trending +45% this month", 
      estimatedTraffic: "4,800 monthly visits"
    }
  ];

  const contentGaps = [
    "Missing content for 'mobile SEO' cluster (High opportunity)",
    "No pillar content for 'content marketing' theme",
    "Competitor has 3x more 'local SEO' content",
    "Missing seasonal content for Q2 planning"
  ];

  const getStatusColor = (status: string) => {
    return contentStatus[status as keyof typeof contentStatus] || contentStatus.draft;
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case "high": return "bg-red-500/20 border-red-500/50 text-red-400";
      case "medium": return "bg-orange-500/20 border-orange-500/50 text-orange-400";  
      case "low": return "bg-blue-500/20 border-blue-500/50 text-blue-400";
      default: return "bg-gray-500/20 border-gray-500/50 text-gray-400";
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="glass-card p-6 rounded-xl">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <PageTitle subtitle="Plan, schedule, and track your content strategy with AI-powered insights">Content Planner</PageTitle>
          </div>
          
          <div className="flex gap-2">
            <Button variant="outline" className="glass-button" aria-label="Import calendar">
              <Calendar size={16} className="mr-2" />
              Import Calendar
            </Button>
            <Button variant="outline" className="glass-button" aria-label="Export schedule">
              <BarChart3 size={16} className="mr-2" />
              Export Schedule
            </Button>
            <Button className="bg-primary hover:bg-primary/90" aria-label="Add content">
              <Plus size={16} className="mr-2" />
              Add Content
            </Button>
            <Button variant="outline" className="glass-button" asChild aria-label="Open Reporting">
              <a href={`/${projectId}/reporting`}>Reporting</a>
            </Button>
          </div>
        </div>
      </div>

      {/* Calendar Controls */}
      <div className="glass-card p-4 rounded-xl">
        <div className="flex items-center justify-between">
          <div className="flex gap-2">
            <Button
              variant={viewMode === "month" ? "default" : "outline"}
              size="sm"
              onClick={() => setViewMode("month")}
              className={viewMode === "month" ? "bg-primary" : "glass-button"}
            >
              Month
            </Button>
            <Button
              variant={viewMode === "week" ? "default" : "outline"}
              size="sm"
              onClick={() => setViewMode("week")}
              className={viewMode === "week" ? "bg-primary" : "glass-button"}
            >
              Week
            </Button>
            <Button
              variant={viewMode === "day" ? "default" : "outline"}
              size="sm"
              onClick={() => setViewMode("day")}
              className={viewMode === "day" ? "bg-primary" : "glass-button"}
            >
              Day
            </Button>
          </div>

          <div className="flex items-center gap-2">
            <Input
              placeholder="New content title"
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              className="glass-button w-56"
              aria-label="New content title"
            />
            <Select value={newType} onValueChange={setNewType}>
              <SelectTrigger className="glass-button w-40" aria-label="Select content type">
                <SelectValue placeholder="Type" />
              </SelectTrigger>
              <SelectContent>
                {[
                  "Blog Post",
                  "Landing Page",
                  "Resource",
                  "Email Newsletter",
                ].map((t) => (
                  <SelectItem key={t} value={t}>
                    {t}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
            <Button
              size="sm"
              className="bg-primary"
              disabled={!newTitle || createPlanItem.isPending}
              onClick={async () => {
                await createPlanItem.mutateAsync({ title: newTitle, content_type: newType, project_id: projectIdNum });
                setNewTitle("");
              }}
              aria-label="Add new content item"
            >
              <Plus size={16} className="mr-2" /> Add
            </Button>
          </div>
        </div>
      </div>

      <Tabs defaultValue="calendar" className="space-y-4" aria-label="Content Planner sections">
        <TabsList className="glass-nav">
          <TabsTrigger value="calendar" aria-label="Calendar view tab">Calendar View</TabsTrigger>
          <TabsTrigger value="strategy" aria-label="Content strategy tab">Content Strategy</TabsTrigger>
          <TabsTrigger value="ideas" aria-label="Idea bank tab">Idea Bank</TabsTrigger>
        </TabsList>

        <TabsContent value="calendar" className="space-y-4">
          {/* Calendar Grid */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                Content Calendar - January 2024
                <div className="flex gap-2">
                  <Badge variant="outline" className={contentStatus.published}>Published (12)</Badge>
                  <Badge variant="outline" className={contentStatus.scheduled}>Scheduled (8)</Badge>
                  <Badge variant="outline" className={contentStatus.inReview}>In Review (5)</Badge>
                  <Badge variant="outline" className={contentStatus.draft}>Draft (15)</Badge>
                </div>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {!planItems && (
                  <div className="space-y-2" role="status" aria-label="Loading calendar">
                    {Array.from({ length: 5 }).map((_, i) => (
                      <div key={i} className="h-16 w-full bg-muted rounded animate-pulse" />
                    ))}
                  </div>
                )}
                {planItems && scheduledContent.length === 0 && (
                  <div className="text-sm text-muted-foreground">No scheduled content yet. Use Add to create your first item.</div>
                )}
                {scheduledContent.map((content) => (
                  <div 
                    key={content.id}
                    className="flex items-center gap-4 p-4 rounded-lg glass-button"
                  >
                    <div className="flex items-center gap-3">
                      <div className="w-3 h-3 rounded-full bg-primary"></div>
                      <div className="text-sm text-muted-foreground">{content.date}</div>
                    </div>

                    <div className="flex-1">
                      <h4 className="font-medium">{content.title}</h4>
                      <div className="flex items-center gap-2 mt-1">
                        <Badge variant="outline" className="text-xs">{content.type}</Badge>
                        <Badge variant="outline" className={`text-xs ${getStatusColor(content.status)}`}>
                          {content.status}
                        </Badge>
                        <span className="text-sm text-muted-foreground">by {content.author}</span>
                      </div>
                      <div className="flex items-center gap-4 mt-2 text-sm text-muted-foreground">
                        {/* Metrics omitted for baseline wiring; backend can supply later */}
                      </div>
                    </div>

                    <div className="flex gap-2">
                      <Button variant="ghost" size="sm" className="glass-button" aria-label={`Preview ${content.title}`}>
                        <Eye size={14} />
                      </Button>
                      <Button variant="ghost" size="sm" className="glass-button" aria-label={`Edit ${content.title}`}>
                        <Edit size={14} />
                      </Button>
                      <Button variant="ghost" size="sm" className="glass-button" aria-label={`Delete ${content.title}`}>
                        <Trash2 size={14} />
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="strategy" className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Content Gaps */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Target size={20} className="text-primary" />
                  Content Gaps Analysis
                </CardTitle>
                <CardDescription>AI-identified opportunities in your content strategy</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {contentGaps.map((gap, index) => (
                    <div key={index} className="flex items-start gap-3 p-3 rounded-lg glass-button">
                      <div className="w-2 h-2 rounded-full bg-orange-400 mt-2 flex-shrink-0"></div>
                      <div className="text-sm">{gap}</div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Performance Insights */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp size={20} className="text-primary" />
                  Performance Insights
                </CardTitle>
                <CardDescription>Content performance trends and recommendations</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex justify-between items-center p-3 rounded-lg glass-button">
                    <div>
                      <div className="font-medium">How-to Guides</div>
                      <div className="text-sm text-muted-foreground">Perform 3x better than news</div>
                    </div>
                    <Badge className="bg-green-500/20 border-green-500/50 text-green-400">+320%</Badge>
                  </div>
                  
                  <div className="flex justify-between items-center p-3 rounded-lg glass-button">
                    <div>
                      <div className="font-medium">Tuesday Publishing</div>
                      <div className="text-sm text-muted-foreground">Best engagement day</div>
                    </div>
                    <Badge className="bg-blue-500/20 border-blue-500/50 text-blue-400">+45%</Badge>
                  </div>

                  <div className="flex justify-between items-center p-3 rounded-lg glass-button">
                    <div>
                      <div className="font-medium">Long-form Content</div>
                      <div className="text-sm text-muted-foreground">2000+ words get more shares</div>
                    </div>
                    <Badge className="bg-green-500/20 border-green-500/50 text-green-400">+180%</Badge>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="ideas" className="space-y-4">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <Lightbulb size={20} className="text-primary" />
                  Unscheduled Content Ideas
                </div>
                <Button className="bg-primary hover:bg-primary/90">
                  <Plus size={16} className="mr-2" />
                  Generate More Ideas
                </Button>
              </CardTitle>
              <CardDescription>AI-powered content suggestions based on trends and opportunities</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {unscheduledIdeas.length === 0 && (
                  <div className="text-sm text-muted-foreground">No unscheduled ideas yet.</div>
                )}
                {unscheduledIdeas.map((idea) => (
                  <div 
                    key={idea.id}
                    className="flex items-center gap-4 p-4 rounded-lg glass-button"
                  >
                    <div className="flex items-center gap-3">
                      <Badge variant="outline" className={`${getPriorityColor(idea.priority)}`}>
                        {idea.priority} priority
                      </Badge>
                    </div>

                    <div className="flex-1">
                      <h4 className="font-medium">{idea.title}</h4>
                      <div className="text-sm text-muted-foreground mt-1">
                        <span className="text-primary">{idea.source}:</span> {idea.opportunity}
                      </div>
                      <div className="text-sm text-muted-foreground mt-1">
                        Est. {idea.estimatedTraffic}
                      </div>
                    </div>

                    <div className="flex gap-2">
                      <Button variant="outline" size="sm" className="glass-button" aria-label={`Schedule idea ${idea.title}`}>
                        Schedule
                      </Button>
                      <Button variant="outline" size="sm" className="glass-button" aria-label={`Research idea ${idea.title}`}>
                        Research
                      </Button>
                    </div>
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

export default ContentPlanner;