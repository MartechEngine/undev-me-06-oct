"use client";

import React, { useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Search, Copy, Star, Plus, Edit } from "lucide-react";

const PromptLibrary = () => {
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("all");

  const mockPrompts = [
    {
      id: "1",
      title: "SEO Content Brief Generator",
      category: "seo",
      description: "Generate comprehensive content briefs for SEO-optimized articles",
      prompt: "Create a detailed content brief for [TOPIC] targeting the keyword [KEYWORD]. Include: 1) Target audience analysis 2) Content structure with H2/H3 headings 3) Key points to cover 4) Internal linking opportunities 5) Meta title and description suggestions",
      tags: ["content", "seo", "brief"],
      favorite: true,
      uses: 127
    },
    {
      id: "2", 
      title: "Competitor Analysis Prompt",
      category: "research",
      description: "Analyze competitor strategies and identify opportunities",
      prompt: "Analyze the top 3 competitors for [YOUR BUSINESS] in [INDUSTRY]. For each competitor, identify: 1) Their unique value proposition 2) Content strategy strengths 3) SEO gaps we can exploit 4) Social media approach 5) Opportunities for differentiation",
      tags: ["competitor", "analysis", "strategy"],
      favorite: false,
      uses: 89
    },
    {
      id: "3",
      title: "Social Media Caption Creator",
      category: "social",
      description: "Generate engaging social media captions for different platforms",
      prompt: "Create social media captions for [CONTENT TOPIC] for LinkedIn, Twitter, and Instagram. Each should: 1) Match the platform's tone 2) Include relevant hashtags 3) Have a clear call-to-action 4) Be optimized for engagement",
      tags: ["social", "captions", "engagement"],
      favorite: true,
      uses: 203
    }
  ];

  const categories = [
    { id: "all", name: "All Prompts", count: 42 },
    { id: "seo", name: "SEO & Content", count: 15 },
    { id: "research", name: "Market Research", count: 8 },
    { id: "social", name: "Social Media", count: 12 },
    { id: "strategy", name: "Strategy", count: 7 }
  ];

  const filteredPrompts = mockPrompts.filter(prompt => {
    const matchesSearch = prompt.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         prompt.tags.some(tag => tag.toLowerCase().includes(searchTerm.toLowerCase()));
    const matchesCategory = selectedCategory === "all" || prompt.category === selectedCategory;
    return matchesSearch && matchesCategory;
  });

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-primary">
            AI Prompt Library
          </h1>
          <p className="text-muted-foreground mt-2">
            Curated collection of AI prompts for SEO, content, and marketing tasks
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" asChild aria-label="Export to Reporting">
            <a href="../reporting">Export to Reporting</a>
          </Button>
          <Button variant="outline" asChild aria-label="Send to Planner">
            <a href="../social-ads/SocialPlanner">Send to Planner</a>
          </Button>
          <Button>
            <Plus className="h-4 w-4 mr-2" />
            Create Prompt
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div className="lg:col-span-1">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle className="text-sm">Categories</CardTitle>
            </CardHeader>
            <CardContent className="space-y-2">
              {categories.map((category) => (
                <Button
                  key={category.id}
                  variant={selectedCategory === category.id ? "default" : "ghost"}
                  className="w-full justify-between"
                  onClick={() => setSelectedCategory(category.id)}
                  aria-pressed={selectedCategory === category.id}
                  aria-label={`Category: ${category.name}`}
                >
                  <span className="text-sm">{category.name}</span>
                  <Badge variant="outline" className="text-xs">
                    {category.count}
                  </Badge>
                </Button>
              ))}
            </CardContent>
          </Card>
        </div>

        <div className="lg:col-span-3 space-y-6">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search prompts by title or tags..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-10"
              aria-label="Search prompts"
            />
          </div>

          <div className="grid grid-cols-1 gap-6">
            {filteredPrompts.length === 0 && (
              <Card className="glass-card border-white/10 p-6 text-center">
                <div className="text-muted-foreground">No prompts match your search. Try different keywords or categories.</div>
              </Card>
            )}
            {filteredPrompts.map((prompt) => (
              <Card key={prompt.id} className="glass-card border-white/10">
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div>
                      <div className="flex items-center gap-2">
                        <CardTitle className="text-lg">{prompt.title}</CardTitle>
                        {prompt.favorite && <Star className="h-4 w-4 text-yellow-400" />}
                      </div>
                      <CardDescription className="mt-1">{prompt.description}</CardDescription>
                    </div>
                    <Badge variant="outline" className="capitalize">
                      {prompt.category}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="p-4 bg-muted/20 rounded-lg font-mono text-sm">
                    {prompt.prompt}
                  </div>

                  <div className="flex flex-wrap gap-1">
                    {prompt.tags.map((tag, index) => (
                      <Badge key={index} variant="secondary" className="text-xs">
                        {tag}
                      </Badge>
                    ))}
                  </div>

                  <div className="flex items-center justify-between">
                    <div className="text-sm text-muted-foreground">
                      Used {prompt.uses} times
                    </div>
                    <div className="flex items-center gap-2">
                      <Button size="sm" variant="outline">
                        <Copy className="h-4 w-4 mr-1" />
                        Copy
                      </Button>
                      <Button size="sm" variant="outline">
                        <Edit className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default PromptLibrary;