"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Slider } from "@/components/ui/slider";
import { Textarea } from "@/components/ui/textarea";
import { Search, Upload, Download, TrendingUp, TrendingDown, Minus, Eye, FileText } from "lucide-react";

const KeywordResearch = () => {
  const [volumeRange, setVolumeRange] = useState([100, 100000]);
  const [difficultyRange, setDifficultyRange] = useState([0, 100]);

  const keywordData = [
    {
      keyword: "digital marketing",
      volume: "49,500/mo",
      difficulty: "Hard (78)",
      cpc: "$12.34",
      trend: "up",
      trendValue: "+15%",
      serpFeatures: ["Featured Snippet", "People Also Ask"],
      tracked: false
    },
    {
      keyword: "SEO audit",
      volume: "8,100/mo", 
      difficulty: "Medium (45)",
      cpc: "$8.90",
      trend: "down",
      trendValue: "-5%",
      serpFeatures: ["Local Pack", "Images"],
      tracked: true
    },
    {
      keyword: "content strategy",
      volume: "12,100/mo",
      difficulty: "Medium (52)",
      cpc: "$6.78",
      trend: "stable",
      trendValue: "Stable",
      serpFeatures: ["Videos", "Related Searches"],
      tracked: false
    }
  ];

  const getDifficultyColor = (difficulty: string) => {
    if (difficulty.includes("Hard")) return "text-red-400";
    if (difficulty.includes("Medium")) return "text-orange-400";
    return "text-green-400";
  };

  const getTrendIcon = (trend: string) => {
    if (trend === "up") return <TrendingUp size={14} className="text-green-400" />;
    if (trend === "down") return <TrendingDown size={14} className="text-red-400" />;
    return <Minus size={14} className="text-muted-foreground" />;
  };

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      {/* Page Header (outside cards) */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <PageTitle subtitle="Discover high-opportunity keywords for your content strategy">Keyword Research</PageTitle>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" className="glass-button" aria-label="Import keywords CSV">
            <Upload size={16} className="mr-2" />
            Import CSV
          </Button>
          <Button variant="outline" className="glass-button" aria-label="Export keyword data">
            <Download size={16} className="mr-2" />
            Export Data
          </Button>
        </div>
      </div>

      {/* Search & Discovery Section */}
      <div className="glass-card p-6 rounded-xl">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Keyword Input */}
          <div className="lg:col-span-2">
            <label className="text-sm font-medium mb-2 block">Seed Keywords</label>
            <Textarea
              placeholder="Enter keywords like 'digital marketing', 'SEO tools', 'content optimization'..."
              className="glass-button min-h-[100px] mb-3"
              aria-label="Seed keywords"
            />
            <div className="text-sm text-muted-foreground mb-4">
              💡 AI Suggestion: Based on your site, try: 'content optimization', 'rank tracking', 'competitor analysis'
            </div>
            <Button className="bg-primary hover:bg-primary/90" aria-label="Find keywords">
              <Search size={16} className="mr-2" />
              Find Keywords
            </Button>
          </div>

          {/* Filter Controls */}
          <div className="space-y-4">
            <div>
              <label className="text-sm font-medium mb-2 block">Location</label>
              <Select defaultValue="us">
                <SelectTrigger className="glass-button" aria-label="Select location">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="us">United States</SelectItem>
                  <SelectItem value="ca">Canada</SelectItem>
                  <SelectItem value="uk">United Kingdom</SelectItem>
                  <SelectItem value="au">Australia</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div>
              <label className="text-sm font-medium mb-2 block">Language</label>
              <Select defaultValue="en">
                <SelectTrigger className="glass-button" aria-label="Select language">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="en">English</SelectItem>
                  <SelectItem value="es">Spanish</SelectItem>
                  <SelectItem value="fr">French</SelectItem>
                  <SelectItem value="de">German</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div>
              <label className="text-sm font-medium mb-2 block">
                Search Volume: {volumeRange[0].toLocaleString()} - {volumeRange[1].toLocaleString()}+
              </label>
              <Slider
                value={volumeRange}
                onValueChange={setVolumeRange}
                max={100000}
                min={100}
                step={100}
                className="w-full"
                aria-label="Search volume range"
              />
            </div>

            <div>
              <label className="text-sm font-medium mb-2 block">
                Difficulty: {difficultyRange[0]} - {difficultyRange[1]}
              </label>
              <Slider
                value={difficultyRange}
                onValueChange={setDifficultyRange}
                max={100}
                min={0}
                step={1}
                className="w-full"
                aria-label="Difficulty range"
              />
            </div>
          </div>
        </div>
      </div>

      {/* Results Table */}
      <Card className="glass-card p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-semibold">Keyword Opportunities</h3>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" className="glass-button" aria-label="Track selected keywords">
              Track Selected
            </Button>
            <Button variant="outline" size="sm" className="glass-button" aria-label="Add to content">
              Add to Content
            </Button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="border-b border-white/10">
                <th className="text-left p-3 font-medium">Keyword</th>
                <th className="text-left p-3 font-medium">Volume</th>
                <th className="text-left p-3 font-medium">Difficulty</th>
                <th className="text-left p-3 font-medium">CPC</th>
                <th className="text-left p-3 font-medium">Trend</th>
                <th className="text-left p-3 font-medium">SERP Features</th>
                <th className="text-left p-3 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody>
              {keywordData.length === 0 && (
                <tr>
                  <td colSpan={7} className="p-6 text-center text-sm text-muted-foreground">No keyword suggestions yet. Try a different seed or filters.</td>
                </tr>
              )}
              {keywordData.map((item, index) => (
                <tr key={index} className="border-b border-white/5 hover:bg-white/5">
                  <td className="p-3">
                    <div className="font-medium">{item.keyword}</div>
                  </td>
                  <td className="p-3">
                    <div className="font-medium">{item.volume}</div>
                  </td>
                  <td className="p-3">
                    <div className={`font-medium ${getDifficultyColor(item.difficulty)}`}>
                      {item.difficulty}
                    </div>
                  </td>
                  <td className="p-3">
                    <div className="font-medium">{item.cpc}</div>
                  </td>
                  <td className="p-3">
                    <div className="flex items-center gap-1">
                      {getTrendIcon(item.trend)}
                      <span className="text-sm">{item.trendValue}</span>
                    </div>
                  </td>
                  <td className="p-3">
                    <div className="flex flex-wrap gap-1">
                      {item.serpFeatures.map((feature, idx) => (
                        <Badge key={idx} variant="outline" className="text-xs">
                          {feature}
                        </Badge>
                      ))}
                    </div>
                  </td>
                  <td className="p-3">
                    <div className="flex gap-1">
                      <Button 
                        variant="outline" 
                        size="sm" 
                        className={`glass-button ${item.tracked ? 'bg-primary/20 border-primary/50' : ''}`}
                        aria-label={item.tracked ? `Stop tracking ${item.keyword}` : `Track ${item.keyword}`}
                      >
                        {item.tracked ? 'Tracking' : 'Track'}
                      </Button>
                      <Button variant="ghost" size="sm" className="glass-button" aria-label={`View SERP for ${item.keyword}`}>
                        <Eye size={14} />
                      </Button>
                      <Button variant="ghost" size="sm" className="glass-button" aria-label={`Create brief for ${item.keyword}`}>
                        <FileText size={14} />
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};

export default KeywordResearch;
