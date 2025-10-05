"use client";

import React, { useEffect, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Checkbox } from "@/components/ui/checkbox";
import { 
  FileText, 
  Link, 
  Sparkles, 
  Download,
  Share2, 
  Linkedin, 
  Twitter, 
  Instagram, 
  Facebook, 
  Mail, 
  Megaphone, 
  Palette
} from "lucide-react";
import { useParams } from "next/navigation";
import { usePrimaryDomain } from "@/hooks/useProjects";
const ContentRepurpose = () => {
  const [selectedChannels, setSelectedChannels] = useState<string[]>([]);
  const [sourceUrl, setSourceUrl] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);
  const { projectId } = useParams<{ projectId: string }>();
  const primaryDomain = usePrimaryDomain(Number(projectId || 0));

  // Prefill source URL with primary domain if empty
  useEffect(() => {
    if (!sourceUrl && primaryDomain) {
      const urlish = primaryDomain.startsWith("http") ? primaryDomain : `https://${primaryDomain}`;
      setSourceUrl(urlish);
    }
  }, [primaryDomain, sourceUrl]);

  const channels = [
    { id: "linkedin", name: "LinkedIn", icon: <Linkedin size={16} />, description: "Professional posts & carousels" },
    { id: "twitter", name: "X/Twitter", icon: <Twitter size={16} />, description: "Thread & single tweets" },
    { id: "instagram", name: "Instagram", icon: <Instagram size={16} />, description: "Stories & feed posts" },
    { id: "facebook", name: "Facebook", icon: <Facebook size={16} />, description: "Organic & paid posts" },
    { id: "email", name: "Email", icon: <Mail size={16} />, description: "Newsletter & campaigns" },
    { id: "ads", name: "Ads Copy", icon: <Megaphone size={16} />, description: "Ad headlines & copy" }
  ];

  const handleChannelToggle = (channelId: string) => {
    setSelectedChannels(prev => 
      prev.includes(channelId) 
        ? prev.filter(id => id !== channelId)
        : [...prev, channelId]
    );
  };

  const handleGenerate = async () => {
    setIsGenerating(true);
    // Simulate generation process
    setTimeout(() => setIsGenerating(false), 3000);
  };

  return (
    <div className="p-6 md:p-8 space-y-8 animate-fade-in">
      <div>
        <PageTitle subtitle="Transform your blog content into multi-channel campaigns with AI-powered repurposing">
          Content Repurpose
        </PageTitle>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Input Section */}
        <div className="lg:col-span-1 space-y-6">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileText size={20} />
                Source Content
              </CardTitle>
              <CardDescription>
                Select your source blog post or article
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label htmlFor="source-url">Blog URL</Label>
                <div className="flex gap-2 mt-2">
                  <Input 
                    id="source-url"
                    placeholder="https://yourblog.com/article"
                    value={sourceUrl}
                    onChange={(e) => setSourceUrl(e.target.value)}
                  />
                  <Button variant="outline" size="icon">
                    <Link size={16} />
                  </Button>
                </div>
                <p className="text-xs text-muted-foreground mt-1">
                  Must match your project domain{primaryDomain ? ` (${primaryDomain})` : ''}
                </p>
              </div>

              <div>
                <Label>Or Select Existing Article</Label>
                <Select>
                  <SelectTrigger className="mt-2">
                    <SelectValue placeholder="Choose from your content" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="article-1">
                      <div className="flex flex-col items-start">
                        <span>The Complete SEO Guide</span>
                        <span className="text-xs text-muted-foreground">Published 2 days ago</span>
                      </div>
                    </SelectItem>
                    <SelectItem value="article-2">
                      <div className="flex flex-col items-start">
                        <span>AI in Marketing: 2025 Trends</span>
                        <span className="text-xs text-muted-foreground">Published 1 week ago</span>
                      </div>
                    </SelectItem>
                    <SelectItem value="article-3">
                      <div className="flex flex-col items-start">
                        <span>Content Strategy Fundamentals</span>
                        <span className="text-xs text-muted-foreground">Published 2 weeks ago</span>
                      </div>
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </CardContent>
          </Card>

          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Output Channels</CardTitle>
              <CardDescription>
                Select where you want to repurpose this content
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-3">
              {channels.map(channel => (
                <div key={channel.id} className="flex items-center space-x-3">
                  <Checkbox 
                    id={channel.id}
                    checked={selectedChannels.includes(channel.id)}
                    onCheckedChange={() => handleChannelToggle(channel.id)}
                  />
                  <div className="flex items-center gap-2 flex-1">
                    {channel.icon}
                    <div className="flex-1">
                      <label htmlFor={channel.id} className="text-sm font-medium cursor-pointer">
                        {channel.name}
                      </label>
                      <p className="text-xs text-muted-foreground">{channel.description}</p>
                    </div>
                  </div>
                </div>
              ))}
            </CardContent>
          </Card>

          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Palette size={16} />
                Options
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label>Brand Voice</Label>
                <Select defaultValue="professional">
                  <SelectTrigger className="mt-2">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="professional">Professional</SelectItem>
                    <SelectItem value="casual">Casual & Friendly</SelectItem>
                    <SelectItem value="authoritative">Authoritative</SelectItem>
                    <SelectItem value="conversational">Conversational</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label>Target Audience</Label>
                <Select defaultValue="marketers">
                  <SelectTrigger className="mt-2">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="marketers">Digital Marketers</SelectItem>
                    <SelectItem value="executives">C-Level Executives</SelectItem>
                    <SelectItem value="entrepreneurs">Entrepreneurs</SelectItem>
                    <SelectItem value="general">General Business</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div>
                <Label htmlFor="cta">Call to Action</Label>
                <Input 
                  id="cta"
                  placeholder="Visit our website"
                  className="mt-2"
                />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Generation Area */}
        <div className="lg:col-span-2">
          <Card className="glass-card border-white/10 h-full">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Sparkles size={20} className="text-primary" />
                    Generated Content
                  </CardTitle>
                  <CardDescription>
                    AI-powered repurposed content for your selected channels
                  </CardDescription>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="secondary" className="text-xs">
                    Credits: 15 per channel
                  </Badge>
                  <Button 
                    onClick={handleGenerate}
                    disabled={!sourceUrl || selectedChannels.length === 0 || isGenerating}
                  >
                    {isGenerating ? (
                      <>
                        <Sparkles className="mr-2 h-4 w-4 animate-spin" />
                        Generating...
                      </>
                    ) : (
                      <>
                        <Sparkles className="mr-2 h-4 w-4" />
                        Generate Content
                      </>
                    )}
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {selectedChannels.length === 0 ? (
                <div className="text-center py-12">
                  <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-muted/20 flex items-center justify-center">
                    <Share2 size={24} className="text-muted-foreground" />
                  </div>
                  <p className="text-muted-foreground mb-4">Select channels to start generating content</p>
                  <p className="text-sm text-muted-foreground">
                    Choose from LinkedIn, Twitter, Instagram, Facebook, Email, and Ads
                  </p>
                </div>
              ) : (
                <div className="space-y-6">
                  {selectedChannels.map(channelId => {
                    const channel = channels.find(c => c.id === channelId);
                    return (
                      <div key={channelId} className="border border-white/10 rounded-lg p-4">
                        <div className="flex items-center justify-between mb-3">
                          <div className="flex items-center gap-2">
                            {channel?.icon}
                            <span className="font-medium">{channel?.name}</span>
                          </div>
                          <div className="flex items-center gap-2">
                            <Button variant="ghost" size="sm">
                              <Download size={14} />
                            </Button>
                          </div>
                        </div>
                        
                        {isGenerating ? (
                          <div className="flex items-center justify-center py-8">
                            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
                          </div>
                        ) : (
                          <div className="space-y-3">
                            {channelId === 'linkedin' && (
                              <>
                                <div className="p-3 bg-background/50 rounded">
                                  <Label className="text-xs font-medium text-muted-foreground">POST COPY</Label>
                                  <p className="text-sm mt-2">
                                    🚀 The Complete SEO Guide: Everything You Need to Know in 2025
                                    
                                    SEO isn't just about keywords anymore. Here's what's really driving organic growth...
                                    
                                    Key takeaways from our latest research:
                                    ✓ AI-optimized content gets 3x more visibility
                                    ✓ Schema markup is now essential (not optional)
                                    ✓ Core Web Vitals directly impact rankings
                                    
                                    Read the full guide → [link]
                                    
                                    #SEO #DigitalMarketing #ContentStrategy
                                  </p>
                                </div>
                                <div className="p-3 bg-background/50 rounded">
                                  <Label className="text-xs font-medium text-muted-foreground">CAROUSEL SCRIPT</Label>
                                  <p className="text-sm mt-2">
                                    Slide 1: "5 SEO Mistakes Killing Your Rankings"
                                    Slide 2: "Mistake #1: Ignoring AI Optimization"
                                    Slide 3: "Mistake #2: Missing Schema Markup"
                                    ...
                                  </p>
                                </div>
                              </>
                            )}
                            
                            {channelId === 'twitter' && (
                              <div className="p-3 bg-background/50 rounded">
                                <Label className="text-xs font-medium text-muted-foreground">TWITTER THREAD</Label>
                                <div className="text-sm mt-2 space-y-2">
                                  <p>1/8 🧵 SEO in 2025 is completely different from what you learned 5 years ago.</p>
                                  <p>2/8 The biggest shift? AI optimization is now as important as traditional SEO.</p>
                                  <p>3/8 Here's what changed and how to adapt your strategy:</p>
                                  <p className="text-muted-foreground">... (thread continues)</p>
                                </div>
                              </div>
                            )}

                            {channelId === 'email' && (
                              <>
                                <div className="p-3 bg-background/50 rounded">
                                  <Label className="text-xs font-medium text-muted-foreground">SUBJECT LINE</Label>
                                  <p className="text-sm mt-2">The SEO strategy that increased our traffic by 340%</p>
                                </div>
                                <div className="p-3 bg-background/50 rounded">
                                  <Label className="text-xs font-medium text-muted-foreground">EMAIL BODY</Label>
                                  <p className="text-sm mt-2">
                                    Hi [Name],
                                    
                                    Last quarter, we completely transformed our SEO approach...
                                    
                                    The result? A 340% increase in organic traffic.
                                    
                                    I've documented the entire strategy in our latest guide...
                                  </p>
                                </div>
                              </>
                            )}
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
};

export default ContentRepurpose;