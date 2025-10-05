"use client";

import React, { useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { MapPin, Star, Globe, TrendingUp } from "lucide-react";

const LocalSEO = () => {
  const [location, setLocation] = useState("");
  const [business, setBusiness] = useState("");

  const localMetrics = [
    {
      title: "Google My Business",
      value: "Verified",
      status: "success",
      icon: <Globe className="h-4 w-4" />
    },
    {
      title: "Average Rating",
      value: "4.8",
      status: "success",
      icon: <Star className="h-4 w-4" />
    },
    {
      title: "Total Reviews",
      value: "247",
      status: "success",
      icon: <Star className="h-4 w-4" />
    },
    {
      title: "Citations",
      value: "89",
      status: "warning",
      icon: <MapPin className="h-4 w-4" />
    }
  ];

  const localKeywords = [
    {
      keyword: "digital marketing agency near me",
      position: 2,
      location: "New York, NY",
      volume: 1200,
      change: "+3"
    },
    {
      keyword: "seo services NYC",
      position: 1,
      location: "New York, NY", 
      volume: 800,
      change: "0"
    },
    {
      keyword: "web design company Manhattan",
      position: 4,
      location: "New York, NY",
      volume: 600,
      change: "-1"
    }
  ];

  const competitors = [
    {
      name: "ABC Marketing",
      rating: 4.6,
      reviews: 189,
      position: 1,
      distance: "0.3 miles"
    },
    {
      name: "Digital Solutions Pro",
      rating: 4.4,
      reviews: 156,
      position: 2,
      distance: "0.5 miles"
    },
    {
      name: "NYC SEO Experts",
      rating: 4.7,
      reviews: 203,
      position: 3,
      distance: "0.8 miles"
    }
  ];

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div>
        <PageTitle subtitle="Track and optimize your local search presence">Local SEO</PageTitle>
        <div className="mt-2 flex gap-2">
          <Button variant="outline" className="glass-button" asChild aria-label="Open Rank Tracking">
            <a href="../RankTracking">Rank Tracking</a>
          </Button>
        </div>
      </div>

      {/* Local Business Setup */}
      <Card className="glass-card border-white/10">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <MapPin className="h-5 w-5" />
            Local Business Profile
          </CardTitle>
          <CardDescription>
            Configure your local business information for tracking
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Input
              placeholder="Business name..."
              value={business}
              onChange={(e) => setBusiness(e.target.value)}
            />
            <Input
              placeholder="Primary location..."
              value={location}
              onChange={(e) => setLocation(e.target.value)}
            />
          </div>
          <Button className="gradient-primary">
            <MapPin className="h-4 w-4 mr-2" />
            Update Local Profile
          </Button>
        </CardContent>
      </Card>

      <Tabs defaultValue="overview" className="space-y-6">
        <TabsList className="grid w-full grid-cols-4">
          <TabsTrigger value="overview">Overview</TabsTrigger>
          <TabsTrigger value="rankings">Local Rankings</TabsTrigger>
          <TabsTrigger value="competitors">Competitors</TabsTrigger>
          <TabsTrigger value="citations">Citations</TabsTrigger>
        </TabsList>

        <TabsContent value="overview" className="space-y-6">
          {/* Local Metrics */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {localMetrics.map((metric, index) => (
              <Card key={index} className="glass-card border-white/10">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-muted-foreground">{metric.title}</p>
                      <p className="text-2xl font-bold">{metric.value}</p>
                    </div>
                    <div className={`p-2 rounded-lg ${
                      metric.status === 'success' ? 'bg-green-500/20 text-green-400' :
                      metric.status === 'warning' ? 'bg-yellow-500/20 text-yellow-400' :
                      'bg-red-500/20 text-red-400'
                    }`}>
                      {metric.icon}
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* Google My Business Insights */}
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Google My Business Performance</CardTitle>
              <CardDescription>Recent activity and engagement metrics</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="text-center">
                  <div className="text-3xl font-bold text-primary">1,234</div>
                  <div className="text-sm text-muted-foreground">Profile Views (30d)</div>
                  <div className="flex items-center justify-center mt-1">
                    <TrendingUp className="h-3 w-3 text-green-400 mr-1" />
                    <span className="text-xs text-green-400">+12%</span>
                  </div>
                </div>
                <div className="text-center">
                  <div className="text-3xl font-bold text-primary">456</div>
                  <div className="text-sm text-muted-foreground">Search Queries</div>
                  <div className="flex items-center justify-center mt-1">
                    <TrendingUp className="h-3 w-3 text-green-400 mr-1" />
                    <span className="text-xs text-green-400">+8%</span>
                  </div>
                </div>
                <div className="text-center">
                  <div className="text-3xl font-bold text-primary">89</div>
                  <div className="text-sm text-muted-foreground">Direction Requests</div>
                  <div className="flex items-center justify-center mt-1">
                    <TrendingUp className="h-3 w-3 text-green-400 mr-1" />
                    <span className="text-xs text-green-400">+15%</span>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="rankings" className="space-y-6">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Local Keyword Rankings</CardTitle>
              <CardDescription>Track your local search visibility</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-white/10">
                      <th className="text-left py-3 px-4">Keyword</th>
                      <th className="text-left py-3 px-4">Position</th>
                      <th className="text-left py-3 px-4">Location</th>
                      <th className="text-left py-3 px-4">Volume</th>
                      <th className="text-left py-3 px-4">Change</th>
                    </tr>
                  </thead>
                  <tbody>
                    {localKeywords.map((keyword, index) => (
                      <tr key={index} className="border-b border-white/5">
                        <td className="py-3 px-4 font-medium">{keyword.keyword}</td>
                        <td className="py-3 px-4">
                          <Badge variant="outline">#{keyword.position}</Badge>
                        </td>
                        <td className="py-3 px-4 text-sm text-muted-foreground">{keyword.location}</td>
                        <td className="py-3 px-4">{keyword.volume.toLocaleString()}</td>
                        <td className="py-3 px-4">
                          <Badge variant={
                            keyword.change.startsWith('+') ? 'default' : 
                            keyword.change.startsWith('-') ? 'destructive' : 
                            'secondary'
                          }>
                            {keyword.change}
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

        <TabsContent value="competitors" className="space-y-6">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Local Competitors</CardTitle>
              <CardDescription>Analyze your local competition</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {competitors.map((competitor, index) => (
                  <div key={index} className="flex items-center justify-between p-4 rounded-lg bg-white/5">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 bg-primary/10 rounded-lg flex items-center justify-center">
                        <span className="font-bold text-primary">#{competitor.position}</span>
                      </div>
                      <div>
                        <h3 className="font-medium">{competitor.name}</h3>
                        <div className="flex items-center gap-2 text-sm text-muted-foreground">
                          <Star className="h-3 w-3 text-yellow-400 fill-current" />
                          {competitor.rating} ({competitor.reviews} reviews)
                        </div>
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="text-sm text-muted-foreground">{competitor.distance}</div>
                      <Button variant="outline" size="sm" className="mt-1">
                        Analyze
                      </Button>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="citations" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <Card className="glass-card border-white/10">
              <CardHeader>
                <CardTitle>Citation Health</CardTitle>
                <CardDescription>Your business listings across the web</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between">
                  <span>Google My Business</span>
                  <Badge variant="default">Verified</Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span>Yelp</span>
                  <Badge variant="default">Complete</Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span>Facebook</span>
                  <Badge variant="secondary">Needs Update</Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span>Yellow Pages</span>
                  <Badge variant="destructive">Missing</Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span>Foursquare</span>
                  <Badge variant="default">Complete</Badge>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card border-white/10">
              <CardHeader>
                <CardTitle>NAP Consistency</CardTitle>
                <CardDescription>Name, Address, Phone consistency check</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Name Consistency</span>
                    <Badge variant="default">95%</Badge>
                  </div>
                  <div className="w-full bg-white/10 rounded-full h-2">
                    <div className="bg-primary h-2 rounded-full" style={{ width: '95%' }}></div>
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Address Consistency</span>
                    <Badge variant="secondary">87%</Badge>
                  </div>
                  <div className="w-full bg-white/10 rounded-full h-2">
                    <div className="bg-yellow-400 h-2 rounded-full" style={{ width: '87%' }}></div>
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <span className="text-sm">Phone Consistency</span>
                    <Badge variant="default">98%</Badge>
                  </div>
                  <div className="w-full bg-white/10 rounded-full h-2">
                    <div className="bg-primary h-2 rounded-full" style={{ width: '98%' }}></div>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default LocalSEO;