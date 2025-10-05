"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Search, Star, Image, Video, MapPin, ShoppingCart, Calendar } from "lucide-react";

const SERPFeatures = () => {
  const [keyword, setKeyword] = useState("");
  const [location, setLocation] = useState("");

  const serpFeatures = [
    {
      name: "Featured Snippets",
      icon: <Star className="h-4 w-4" />,
      count: 23,
      trend: "+5",
      description: "Position 0 results with extracted content"
    },
    {
      name: "Images",
      icon: <Image className="h-4 w-4" />,
      count: 45,
      trend: "+2",
      description: "Image packs and visual results"
    },
    {
      name: "Videos",
      icon: <Video className="h-4 w-4" />,
      count: 18,
      trend: "-1",
      description: "Video carousels and thumbnails"
    },
    {
      name: "Local Pack",
      icon: <MapPin className="h-4 w-4" />,
      count: 12,
      trend: "+3",
      description: "Local business listings"
    },
    {
      name: "Shopping",
      icon: <ShoppingCart className="h-4 w-4" />,
      count: 31,
      trend: "+7",
      description: "Product listings and prices"
    },
    {
      name: "Events",
      icon: <Calendar className="h-4 w-4" />,
      count: 8,
      trend: "0",
      description: "Event listings and dates"
    }
  ];

  const mockData = [
    {
      keyword: "digital marketing",
      position: 1,
      url: "example.com/digital-marketing",
      features: ["Featured Snippet", "Images", "Videos"],
      difficulty: "High"
    },
    {
      keyword: "seo tools",
      position: 3,
      url: "example.com/seo-tools",
      features: ["Shopping", "Videos"],
      difficulty: "Medium"
    },
    {
      keyword: "content marketing",
      position: 7,
      url: "example.com/content-marketing",
      features: ["Featured Snippet", "Images"],
      difficulty: "Medium"
    }
  ];

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div>
        <PageTitle subtitle="Track featured snippets, images, videos, and other SERP features in search results">SERP Features</PageTitle>
      </div>

      {/* Search Interface */}
      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Search className="h-5 w-5" />
            SERP Feature Tracker
          </CardTitle>
          <CardDescription>
            Analyze SERP features for your keywords and track opportunities
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Input
              placeholder="Enter keyword..."
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
            />
            <Input
              placeholder="Location (optional)"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
            />
            <Button className="gradient-primary">
              <Search className="h-4 w-4 mr-2" />
              Analyze SERP
            </Button>
          </div>
        </CardContent>
      </Card>

      <Tabs defaultValue="overview" className="space-y-6" aria-label="SERP Features tabs">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="overview" aria-label="Overview tab">Overview</TabsTrigger>
          <TabsTrigger value="tracking" aria-label="Feature tracking tab">Feature Tracking</TabsTrigger>
          <TabsTrigger value="opportunities" aria-label="Opportunities tab">Opportunities</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-6" aria-label="Overview content">
          {/* SERP Features Overview */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {serpFeatures.length === 0 && (
              <div className="col-span-full text-sm text-muted-foreground">No data available.</div>
            )}
            {serpFeatures.map((feature, index) => (
              <Card key={index} className="glass-card border-white/10">
                <CardHeader className="pb-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      {feature.icon}
                      <CardTitle className="text-lg">{feature.name}</CardTitle>
                    </div>
                    <Badge aria-label={`Trend ${feature.trend}`} variant={feature.trend.startsWith('+') ? 'default' : feature.trend.startsWith('-') ? 'destructive' : 'secondary'}>
                      {feature.trend}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="text-2xl font-bold mb-1">{feature.count}</div>
                  <p className="text-sm text-muted-foreground">{feature.description}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>

        <TabsContent value="tracking" className="space-y-6" aria-label="Feature tracking content">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Keyword SERP Feature Tracking</CardTitle>
              <CardDescription>Monitor which SERP features appear for your tracked keywords</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left py-3 px-4">Keyword</th>
                      <th className="text-left py-3 px-4">Position</th>
                      <th className="text-left py-3 px-4">URL</th>
                      <th className="text-left py-3 px-4">SERP Features</th>
                      <th className="text-left py-3 px-4">Difficulty</th>
                    </tr>
                  </thead>
                  <tbody>
                    {mockData.length === 0 && (
                      <tr>
                        <td colSpan={5} className="py-6 text-center text-sm text-muted-foreground">No tracked keywords yet.</td>
                      </tr>
                    )}
                    {mockData.map((row, index) => (
                      <tr key={index} className="border-b border-white/5">
                        <td className="py-3 px-4 font-medium">{row.keyword}</td>
                        <td className="py-3 px-4">
                          <Badge variant="outline">#{row.position}</Badge>
                        </td>
                        <td className="py-3 px-4 text-sm text-muted-foreground">{row.url}</td>
                        <td className="py-3 px-4">
                          <div className="flex gap-1 flex-wrap">
                            {row.features.map((feature, i) => (
                              <Badge key={i} variant="secondary" className="text-xs" aria-label={`Feature ${feature}`}>
                                {feature}
                              </Badge>
                            ))}
                          </div>
                        </td>
                        <td className="py-3 px-4">
                          <Badge variant={row.difficulty === 'High' ? 'destructive' : row.difficulty === 'Medium' ? 'default' : 'secondary'}>
                            {row.difficulty}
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

        <TabsContent value="opportunities" className="space-y-6" aria-label="Opportunities content">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card className="glass-card border-white/10">
              <CardHeader>
                <CardTitle>Featured Snippet Opportunities</CardTitle>
                <CardDescription>Keywords where you could win position 0</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4" aria-label="Featured snippet opportunities list">
                  {[
                    { keyword: "what is seo", position: 3, opportunity: "High" },
                    { keyword: "digital marketing tips", position: 5, opportunity: "Medium" },
                    { keyword: "content strategy guide", position: 4, opportunity: "High" }
                  ].map((item, index) => (
                    <div key={index} className="flex items-center justify-between p-3 rounded-lg bg-white/5">
                      <div>
                        <div className="font-medium">{item.keyword}</div>
                        <div className="text-sm text-muted-foreground">Current position: #{item.position}</div>
                      </div>
                      <Badge aria-label={`Opportunity ${item.opportunity}`} variant={item.opportunity === 'High' ? 'default' : 'secondary'}>
                        {item.opportunity}
                      </Badge>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-white/10">
              <CardHeader>
                <CardTitle>Image Pack Opportunities</CardTitle>
                <CardDescription>Keywords with image pack potential</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4" aria-label="Image pack opportunities list">
                  {[
                    { keyword: "marketing infographics", images: 12, opportunity: "High" },
                    { keyword: "social media templates", images: 8, opportunity: "Medium" },
                    { keyword: "brand design examples", images: 15, opportunity: "High" }
                  ].map((item, index) => (
                    <div key={index} className="flex items-center justify-between p-3 rounded-lg bg-white/5">
                      <div>
                        <div className="font-medium">{item.keyword}</div>
                        <div className="text-sm text-muted-foreground">{item.images} images shown</div>
                      </div>
                      <Badge aria-label={`Opportunity ${item.opportunity}`} variant={item.opportunity === 'High' ? 'default' : 'secondary'}>
                        {item.opportunity}
                      </Badge>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
}
;

export default SERPFeatures;