"use client";

import React, { useState } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Textarea } from "@/components/ui/textarea";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Download, Upload, Sparkles, Square, Circle, Heart } from "lucide-react";
import Image from "next/image";
import PageTitle from "@/components/common/PageTitle";

const AICreativeStudio = () => {
  const [generateOpen, setGenerateOpen] = useState(false);
  const [selectedFormat, setSelectedFormat] = useState("instagram-post");
  const [isGenerating, setIsGenerating] = useState(false);

  const formats = [
    { id: "instagram-post", name: "Instagram Post", size: "1080x1080", icon: Square },
    { id: "facebook-ad", name: "Facebook Ad", size: "1200x628", icon: Circle },
    { id: "linkedin-banner", name: "LinkedIn Banner", size: "1584x396", icon: Square },
    { id: "blog-header", name: "Blog Header", size: "1200x600", icon: Square }
  ];

  const generatedImages = [
    {
      id: 1,
      url: "/assets/5ec3f8f5-d5fa-43a6-bc6d-2e84759d406a.png",
      prompt: "Modern minimalist SEO dashboard design",
      format: "Instagram Post",
      created: "2 hours ago",
      liked: true
    },
    {
      id: 2,
      url: "/assets/7cde59e6-81c6-467f-8b5a-fd5f2be3df08.png",
      prompt: "Digital marketing team collaboration",
      format: "Facebook Ad",
      created: "5 hours ago",
      liked: false
    }
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="px-1">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <PageTitle subtitle="Generate stunning visuals for your marketing campaigns">
              AI Creative Studio
            </PageTitle>
          </div>
          
          <Dialog open={generateOpen} onOpenChange={setGenerateOpen}>
            <DialogTrigger asChild>
              <Button className="bg-primary hover:bg-primary/90">
                <Sparkles size={16} className="mr-2" />
                Generate Creative
              </Button>
            </DialogTrigger>
            <DialogContent className="glass-card border-white/10 max-w-2xl">
              <DialogHeader>
                <DialogTitle>Generate AI Creative</DialogTitle>
              </DialogHeader>
              <div className="space-y-6 pt-4">
                <div className="space-y-2">
                  <div className="space-y-1">
                    <label className="text-sm font-medium block">Content Description</label>
                    <p className="text-xs text-muted-foreground">Describe what you want to create in detail</p>
                  </div>
                  <Textarea 
                    placeholder="Describe what you want to create (e.g., 'Modern SEO dashboard with charts and analytics, professional look, clean design')"
                    className="glass-button min-h-[100px]"
                    aria-label="Content description for AI generation"
                  />
                  <div className="flex flex-wrap gap-2 pt-2">
                    <Badge variant="outline" className="bg-blue-500/10 text-blue-400 border-blue-500/50 cursor-pointer hover:bg-blue-500/20" onClick={() => {/* Add preset to textarea */}}>
                      Modern minimal
                    </Badge>
                    <Badge variant="outline" className="bg-purple-500/10 text-purple-400 border-purple-500/50 cursor-pointer hover:bg-purple-500/20" onClick={() => {/* Add preset to textarea */}}>
                      Vibrant colors
                    </Badge>
                    <Badge variant="outline" className="bg-green-500/10 text-green-400 border-green-500/50 cursor-pointer hover:bg-green-500/20" onClick={() => {/* Add preset to textarea */}}>
                      Professional
                    </Badge>
                    <Badge variant="outline" className="bg-yellow-500/10 text-yellow-400 border-yellow-500/50 cursor-pointer hover:bg-yellow-500/20" onClick={() => {/* Add preset to textarea */}}>
                      Playful
                    </Badge>
                  </div>
                </div>

                <div className="space-y-2">
                  <div className="space-y-1">
                    <label className="text-sm font-medium block">Format</label>
                    <p className="text-xs text-muted-foreground">Select the output format for your creative</p>
                  </div>
                  <div className="grid grid-cols-2 gap-3">
                    {formats.map((format) => {
                      const IconComponent = format.icon;
                      return (
                        <button
                          key={format.id}
                          onClick={() => setSelectedFormat(format.id)}
                          className={`p-4 glass-button rounded-lg text-left transition-colors
                            ${selectedFormat === format.id ? 'border-primary/50 bg-primary/10' : ''}`}
                          aria-pressed={selectedFormat === format.id}
                          aria-label={`${format.name} format (${format.size})`}
                        >
                          <div className="flex items-center gap-3 mb-2">
                            <IconComponent size={20} className="text-primary" />
                            <span className="font-medium">{format.name}</span>
                          </div>
                          <div className="text-xs text-muted-foreground">{format.size}</div>
                        </button>
                      );
                    })}
                  </div>
                </div>

                <div className="flex items-center justify-between p-4 glass-button rounded-lg bg-background/30">
                  <div>
                    <div className="font-medium">Credit Cost</div>
                    <div className="text-sm text-muted-foreground">This generation will cost 15 credits</div>
                  </div>
                  <Badge className="bg-primary/20 text-primary border-primary/50">15 Credits</Badge>
                </div>

                <div className="space-y-3 pt-4">
                  <div className="p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/30">
                    <div className="flex items-start gap-2">
                      <div className="p-1 rounded-full bg-yellow-500/20">
                        <div className="h-2 w-2 rounded-full bg-yellow-400"></div>
                      </div>
                      <div className="text-xs text-yellow-400">
                        <p className="font-medium">Safe Zone Guidelines</p>
                        <p className="mt-1">Keep important elements within the center 80% of the canvas. Text near edges may be cropped on some platforms.</p>
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex gap-2">
                    <Button 
                      variant="outline" 
                      className="flex-1 glass-button"
                      onClick={() => setGenerateOpen(false)}
                      aria-label="Cancel generation"
                    >
                      Cancel
                    </Button>
                    <Button 
                      className="flex-1 bg-primary hover:bg-primary/90"
                      disabled={isGenerating}
                      aria-disabled={isGenerating}
                      onClick={() => {
                        setIsGenerating(true);
                        setTimeout(() => {
                          setIsGenerating(false);
                          setGenerateOpen(false);
                        }, 800);
                      }}
                      aria-label="Generate creative"
                    >
                      <Sparkles size={16} className="mr-2" />
                      {isGenerating ? 'Generating…' : 'Generate'}
                    </Button>
                </div>
              </div>
              </div>
            </DialogContent>
          </Dialog>

          <div className="flex gap-2">
            <Button variant="outline" className="glass-button" asChild aria-label="Export creatives to Reporting">
              <a href="../reporting">Export to Reporting</a>
            </Button>
            <Button variant="outline" className="glass-button" asChild aria-label="Send creatives to Social Planner">
              <a href="../social-ads/SocialPlanner">Send to Planner</a>
            </Button>
          </div>
        </div>
      </div>

      <Card className="p-6">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-xl font-semibold">Recent Generations</h3>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" className="glass-button">
              <Upload size={16} className="mr-2" />
              Upload Assets
            </Button>
            <Button variant="outline" size="sm" className="glass-button" disabled={generatedImages.length === 0} aria-disabled={generatedImages.length === 0} aria-label="Download all generated assets">
              <Download size={16} className="mr-2" />
              Download All
            </Button>
          </div>
        </div>

        {generatedImages.length === 0 && (
          <div className="text-sm text-muted-foreground">No generations yet. Click “Generate Creative” to get started.</div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
          {generatedImages.map((image) => (
            <Card key={image.id} className="p-4 group">
              <div className="relative mb-4">
                <Image
                  src={image.url}
                  alt={image.prompt}
                  width={800}
                  height={480}
                  className="w-full h-48 object-cover rounded-lg"
                />
                <div className="absolute top-2 right-2 flex gap-1">
                  <Button
                    variant="ghost"
                    size="sm"
                    className="opacity-0 group-hover:opacity-100 transition-opacity bg-background/60 hover:bg-background/80"
                    aria-label={image.liked ? "Unlike" : "Like"}
                  >
                    <Heart size={14} className={image.liked ? "text-red-400 fill-current" : ""} />
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="opacity-0 group-hover:opacity-100 transition-opacity bg-background/60 hover:bg-background/80"
                    aria-label={`Download ${image.format}`}
                  >
                    <Download size={14} />
                  </Button>
                </div>
              </div>
              
              <div className="space-y-2">
                <div className="text-sm font-medium truncate">{image.prompt}</div>
                <div className="flex items-center justify-between">
                  <Badge variant="outline" className="text-xs">{image.format}</Badge>
                  <span className="text-xs text-muted-foreground">{image.created}</span>
                </div>
              </div>

              <div className="flex gap-2 mt-4">
                <Button variant="outline" size="sm" className="flex-1 glass-button">
                  Edit
                </Button>
                <Button variant="outline" size="sm" className="flex-1 glass-button">
                  Regenerate
                </Button>
              </div>
            </Card>
          ))}
        </div>
      </Card>
    </div>
  );
};

export default AICreativeStudio;