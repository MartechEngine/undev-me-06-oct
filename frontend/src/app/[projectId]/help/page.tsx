import React from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { 
  HelpCircle,
  BookOpen,
  MessageCircle,
  Mail,
  Phone,
  Search,
  ExternalLink
} from "lucide-react";

const Help = () => {
  const faqs = [
    {
      question: "How do I start my first SEO audit?",
      answer: "Navigate to DCS & ACS > Audit Dashboard, enter your website URL, and click 'Start Audit'. The system will analyze your site and provide detailed recommendations."
    },
    {
      question: "What is the difference between DCS and ACS scores?",
      answer: "DCS (Digital Content Score) measures your content quality and SEO optimization, while ACS (AI Content Score) evaluates how well your content is optimized for AI systems and search engines."
    },
    {
      question: "How often should I run keyword research?",
      answer: "We recommend running keyword research monthly for established sites, or weekly when launching new content campaigns. Use the Keyword Explorer for comprehensive analysis."
    },
    {
      question: "Can I export my reports?",
      answer: "Yes! Go to Reporting > Exports to download your data in various formats including PDF, CSV, and Excel."
    }
  ];

  const resources = [
    {
      title: "Getting Started Guide",
      description: "Complete walkthrough of all features",
      type: "Documentation",
      link: "#"
    },
    {
      title: "SEO Best Practices",
      description: "Learn advanced SEO techniques",
      type: "Tutorial",
      link: "#"
    },
    {
      title: "API Documentation",
      description: "Integrate with your existing tools",
      type: "API Docs",
      link: "#"
    },
    {
      title: "Video Tutorials",
      description: "Watch step-by-step guides",
      type: "Video",
      link: "#"
    }
  ];

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="glass-card p-6 rounded-xl">
        <div className="flex items-center gap-3">
          <HelpCircle className="h-8 w-8 text-primary" />
          <div>
            <h1 className="text-3xl font-bold text-gradient">Help & Support</h1>
            <p className="text-muted-foreground">
              Find answers, tutorials, and get support for your SEO journey
            </p>
          </div>
        </div>
      </div>

      <Tabs defaultValue="faq" className="space-y-4">
        <TabsList className="glass-card grid grid-cols-4 w-full">
          <TabsTrigger value="faq" className="flex items-center gap-2">
            <BookOpen size={16} />
            <span className="hidden sm:inline">FAQs</span>
          </TabsTrigger>
          <TabsTrigger value="resources" className="flex items-center gap-2">
            <Search size={16} />
            <span className="hidden sm:inline">Resources</span>
          </TabsTrigger>
          <TabsTrigger value="contact" className="flex items-center gap-2">
            <MessageCircle size={16} />
            <span className="hidden sm:inline">Contact</span>
          </TabsTrigger>
          <TabsTrigger value="feedback" className="flex items-center gap-2">
            <Mail size={16} />
            <span className="hidden sm:inline">Feedback</span>
          </TabsTrigger>
        </TabsList>

        <TabsContent value="faq" className="space-y-4">
          <Card className="glass-card">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <BookOpen className="h-5 w-5" />
                Frequently Asked Questions
              </CardTitle>
              <CardDescription>
                Find quick answers to common questions
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              {faqs.map((faq, index) => (
                <div key={index} className="border-b border-border pb-4 last:border-b-0">
                  <h3 className="font-medium text-foreground mb-2">{faq.question}</h3>
                  <p className="text-sm text-muted-foreground">{faq.answer}</p>
                </div>
              ))}
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="resources" className="space-y-4">
          <Card className="glass-card">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Search className="h-5 w-5" />
                Learning Resources
              </CardTitle>
              <CardDescription>
                Tutorials, guides, and documentation to help you succeed
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {resources.map((resource, index) => (
                  <Card key={index} className="border hover:border-primary/50 transition-colors cursor-pointer">
                    <CardContent className="p-4">
                      <div className="flex items-start justify-between">
                        <div className="space-y-2">
                          <h4 className="font-medium">{resource.title}</h4>
                          <p className="text-sm text-muted-foreground">{resource.description}</p>
                          <span className="inline-block text-xs px-2 py-1 rounded-full bg-primary/10 text-primary">
                            {resource.type}
                          </span>
                        </div>
                        <ExternalLink className="h-4 w-4 text-muted-foreground" />
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="contact" className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card className="glass-card">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <MessageCircle className="h-5 w-5" />
                  Contact Support
                </CardTitle>
                <CardDescription>
                  Get direct help from our support team
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center gap-3 p-3 rounded-lg bg-accent/30">
                  <Mail className="h-5 w-5 text-primary" />
                  <div>
                    <p className="font-medium">Email Support</p>
                    <p className="text-sm text-muted-foreground">support@martechengine.com</p>
                  </div>
                </div>
                <div className="flex items-center gap-3 p-3 rounded-lg bg-accent/30">
                  <Phone className="h-5 w-5 text-primary" />
                  <div>
                    <p className="font-medium">Phone Support</p>
                    <p className="text-sm text-muted-foreground">+1 (555) 123-4567</p>
                  </div>
                </div>
                <div className="flex items-center gap-3 p-3 rounded-lg bg-accent/30">
                  <MessageCircle className="h-5 w-5 text-primary" />
                  <div>
                    <p className="font-medium">Live Chat</p>
                    <p className="text-sm text-muted-foreground">Available 24/7</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            <Card className="glass-card">
              <CardHeader>
                <CardTitle>Quick Support</CardTitle>
                <CardDescription>
                  Describe your issue and we'll get back to you
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <label className="text-sm font-medium">Subject</label>
                  <Input placeholder="What do you need help with?" />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Message</label>
                  <Textarea 
                    placeholder="Describe your issue or question..."
                    className="min-h-[100px]"
                  />
                </div>
                <Button className="w-full">Send Message</Button>
              </CardContent>
            </Card>
          </div>
        </TabsContent>

        <TabsContent value="feedback" className="space-y-4">
          <Card className="glass-card">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Mail className="h-5 w-5" />
                Share Your Feedback
              </CardTitle>
              <CardDescription>
                Help us improve by sharing your thoughts and suggestions
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">Feedback Type</label>
                <select className="w-full p-2 rounded-md border border-border bg-background">
                  <option>Feature Request</option>
                  <option>Bug Report</option>
                  <option>General Feedback</option>
                  <option>Improvement Suggestion</option>
                </select>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Your Feedback</label>
                <Textarea 
                  placeholder="Share your thoughts, suggestions, or report issues..."
                  className="min-h-[120px]"
                />
              </div>
              <Button className="w-full">Submit Feedback</Button>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default Help;