"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { 
  Plus, 
  Search, 
  Download, 
  Upload, 
  Trash2, 
  Edit, 
  Target, 
  TrendingUp,
  Filter,
  Tag,
  FileText,
  BarChart3
} from "lucide-react";

const KeywordManager = () => {
  const [selectedList, setSelectedList] = useState("high-intent");
  const [searchTerm, setSearchTerm] = useState("");

  const keywordLists = [
    {
      id: "high-intent",
      name: "High-Intent Keywords",
      count: 23,
      description: "Commercial keywords with strong conversion potential",
      color: "bg-green-500/20 border-green-500/50 text-green-400"
    },
    {
      id: "blog-ideas",
      name: "Blog Post Ideas", 
      count: 45,
      description: "Informational keywords for content creation",
      color: "bg-blue-500/20 border-blue-500/50 text-blue-400"
    },
    {
      id: "competitor",
      name: "Competitor Keywords",
      count: 67,
      description: "Keywords competitors rank for but we don't",
      color: "bg-orange-500/20 border-orange-500/50 text-orange-400"
    },
    {
      id: "local-seo",
      name: "Local SEO Terms",
      count: 18,
      description: "Location-based keywords for local optimization",
      color: "bg-purple-500/20 border-purple-500/50 text-purple-400"
    },
    {
      id: "long-tail",
      name: "Long-tail Opportunities",
      count: 89,
      description: "Low competition, specific search queries",
      color: "bg-cyan-500/20 border-cyan-500/50 text-cyan-400"
    }
  ];

  const keywords = {
    "high-intent": [
      {
        keyword: "SEO audit services",
        volume: "2,400/mo",
        difficulty: "Medium (52)",
        cpc: "$45.67",
        tags: ["Services", "Commercial"],
        notes: "High conversion potential, target for landing page",
        dateAdded: "2024-01-15"
      },
      {
        keyword: "buy marketing automation software", 
        volume: "1,800/mo",
        difficulty: "High (68)",
        cpc: "$78.90",
        tags: ["Software", "Purchase Intent"],
        notes: "Direct competitor to our platform",
        dateAdded: "2024-01-14"
      },
      {
        keyword: "digital marketing consultant cost",
        volume: "890/mo",
        difficulty: "Low (34)",
        cpc: "$32.15",
        tags: ["Pricing", "Consultant"],
        notes: "Create pricing guide content",
        dateAdded: "2024-01-13"
      }
    ],
    "blog-ideas": [
      {
        keyword: "how to improve website SEO",
        volume: "12,100/mo",
        difficulty: "Medium (45)",
        cpc: "$8.90",
        tags: ["How-to", "SEO"],
        notes: "Comprehensive guide opportunity",
        dateAdded: "2024-01-12"
      },
      {
        keyword: "content marketing strategy examples",
        volume: "6,700/mo", 
        difficulty: "Medium (48)",
        cpc: "$12.45",
        tags: ["Strategy", "Examples"],
        notes: "Case study format would work well",
        dateAdded: "2024-01-11"
      }
    ]
  };

  const currentList = keywordLists.find(list => list.id === selectedList);
  const currentKeywords = keywords[selectedList as keyof typeof keywords] || [];

  const getDifficultyColor = (difficulty: string) => {
    if (difficulty.includes("High")) return "text-red-400";
    if (difficulty.includes("Medium")) return "text-orange-400";
    return "text-green-400";
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page Header */}
      <div className="px-1">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div>
            <PageTitle subtitle="Organize and collaborate on keyword lists for your campaigns">Keyword Manager</PageTitle>
          </div>
        </div>

      </div>

      {/* Content */}
      <div className="flex">
        {/* Left Panel - Keyword Lists */}
        <div className="w-1/3 border-r border-white/10 p-6 space-y-6">
          <div className="flex items-center justify-between">
            <h2 className="text-xl font-bold">Keyword Lists</h2>
            <Button size="sm" className="bg-primary hover:bg-primary/90" aria-label="Create new keyword list">
              <Plus size={14} className="mr-2" />
              Create List
            </Button>
          </div>

          <div className="space-y-3">
            {keywordLists.map((list) => (
              <Card 
                key={list.id}
                className={`glass-card cursor-pointer transition-all hover:bg-white/5 ${
                  selectedList === list.id ? 'ring-2 ring-primary/50 bg-primary/5' : ''
                }`}
                onClick={() => setSelectedList(list.id)}
              >
                <CardHeader className="pb-2">
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-sm font-medium">{list.name}</CardTitle>
                    <Badge variant="outline" className={list.color}>
                      {list.count}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent>
                  <CardDescription className="text-xs">
                    {list.description}
                  </CardDescription>
                </CardContent>
              </Card>
            ))}
          </div>

          <div className="pt-4 border-t border-white/10">
            <h3 className="text-sm font-medium text-muted-foreground mb-3">Quick Actions</h3>
            <div className="space-y-2">
              <Button variant="outline" size="sm" className="w-full justify-start glass-button">
                <Upload size={14} className="mr-2" />
                Import CSV
              </Button>
              <Button variant="outline" size="sm" className="w-full justify-start glass-button">
                <Target size={14} className="mr-2" />
                Find New Keywords
              </Button>
              <Button variant="outline" size="sm" className="w-full justify-start glass-button">
                <BarChart3 size={14} className="mr-2" />
                Analyze Gaps
              </Button>
            </div>
          </div>
        </div>

        {/* Right Panel - Keywords List */}
        <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="border-b border-white/10 p-6">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h1 className="text-2xl font-bold">{currentList?.name}</h1>
              <p className="text-muted-foreground">{currentList?.description}</p>
            </div>
            <div className="flex gap-2">
              <Button variant="outline" className="glass-button" aria-label="Add keywords">
                <Plus size={16} className="mr-2" />
                Add Keywords
              </Button>
              <Button variant="outline" className="glass-button" aria-label="Export list">
                <Download size={16} className="mr-2" />
                Export List
              </Button>
              <Button className="bg-primary hover:bg-primary/90" aria-label="Move to Rank Tracker">
                <TrendingUp size={16} className="mr-2" />
                Move to Rank Tracker
              </Button>
            </div>
          </div>

          {/* Search and Filters */}
          <div className="flex gap-4">
            <div className="relative flex-1">
              <Search size={16} className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground" />
              <Input 
                placeholder="Search keywords..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10 glass-button"
                aria-label="Search keywords"
              />
            </div>
            <Button variant="outline" className="glass-button" aria-label="Open filters">
              <Filter size={16} className="mr-2" />
              Filter
            </Button>
            <Button variant="outline" className="glass-button" aria-label="Manage tags">
              <Tag size={16} className="mr-2" />
              Tags
            </Button>
          </div>
        </div>

        {/* Keywords Table */}
        <div className="flex-1 p-6 overflow-auto">
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead>
                <tr className="border-b border-white/10">
                  <th className="text-left p-3 font-medium">Keyword</th>
                  <th className="text-left p-3 font-medium">Volume</th>
                  <th className="text-left p-3 font-medium">Difficulty</th>
                  <th className="text-left p-3 font-medium">CPC</th>
                  <th className="text-left p-3 font-medium">Tags</th>
                  <th className="text-left p-3 font-medium">Notes</th>
                  <th className="text-left p-3 font-medium">Actions</th>
                </tr>
              </thead>
              <tbody>
                {currentKeywords
                  .filter(item => 
                    searchTerm === "" || 
                    item.keyword.toLowerCase().includes(searchTerm.toLowerCase()) ||
                    item.tags.some(tag => tag.toLowerCase().includes(searchTerm.toLowerCase()))
                  )
                  .map((i) => i).length === 0 && (
                    <tr>
                      <td colSpan={7} className="p-6 text-center text-sm text-muted-foreground">No keywords match your search.</td>
                    </tr>
                  )}
                {currentKeywords
                  .filter(item => 
                    searchTerm === "" || 
                    item.keyword.toLowerCase().includes(searchTerm.toLowerCase()) ||
                    item.tags.some(tag => tag.toLowerCase().includes(searchTerm.toLowerCase()))
                  )
                  .map((item, index) => (
                  <tr key={index} className="border-b border-white/5 hover:bg-white/5">
                    <td className="p-3">
                      <div className="font-medium">{item.keyword}</div>
                      <div className="text-xs text-muted-foreground">
                        Added {item.dateAdded}
                      </div>
                    </td>
                    <td className="p-3">
                      <span className="font-medium">{item.volume}</span>
                    </td>
                    <td className="p-3">
                      <span className={getDifficultyColor(item.difficulty)}>
                        {item.difficulty}
                      </span>
                    </td>
                    <td className="p-3">
                      <span className="font-medium">{item.cpc}</span>
                    </td>
                    <td className="p-3">
                      <div className="flex flex-wrap gap-1">
                        {item.tags.map((tag, idx) => (
                          <Badge key={idx} variant="outline" className="text-xs">
                            {tag}
                          </Badge>
                        ))}
                      </div>
                    </td>
                    <td className="p-3 max-w-xs">
                      <div className="text-sm text-muted-foreground truncate">
                        {item.notes}
                      </div>
                    </td>
                    <td className="p-3">
                      <div className="flex gap-1">
                        <Button variant="ghost" size="sm" className="glass-button" aria-label={`Edit ${item.keyword}`}>
                          <Edit size={14} />
                        </Button>
                        <Button variant="ghost" size="sm" className="glass-button" aria-label={`Create brief for ${item.keyword}`}>
                          <FileText size={14} />
                        </Button>
                        <Button variant="ghost" size="sm" className="glass-button" aria-label={`Delete ${item.keyword}`}>
                          <Trash2 size={14} />
                        </Button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Add Keywords Section */}
        <div className="border-t border-white/10 p-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div>
              <label className="text-sm font-medium mb-2 block">Add New Keywords</label>
              <Textarea
                placeholder="Enter keywords (one per line or comma-separated)"
                className="glass-button min-h-[100px]"
              />
            </div>
            <div className="space-y-4">
              <div>
                <label className="text-sm font-medium mb-2 block">Tags</label>
                <Input placeholder="Add tags (comma-separated)" className="glass-button" />
              </div>
              <div>
                <label className="text-sm font-medium mb-2 block">Notes</label>
                <Input placeholder="Optional notes about these keywords" className="glass-button" />
              </div>
              <Button className="w-full bg-primary hover:bg-primary/90">
                <Plus size={16} className="mr-2" />
                Add Keywords to List
              </Button>
            </div>
          </div>
        </div>
        </div>
      </div>
    </div>
  );
};

export default KeywordManager;