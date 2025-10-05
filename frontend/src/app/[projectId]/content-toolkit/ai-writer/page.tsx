"use client";

import React, { useEffect, useRef, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { useParams } from "next/navigation";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useToast } from "@/components/ui/use-toast";
import { 
  FileText, 
  Sparkles, 
  Save, 
  Share, 
  Zap, 
  Target, 
  Brain,
  TrendingUp,
  MessageSquare,
  Send,
  Search,
  Link,
  Eye,
  CheckCircle,
  AlertTriangle,
  BarChart3,
  Clock,
  Lightbulb,
  Copy,
  RefreshCw,
  Paperclip
} from "lucide-react";
import { useEvidenceDrawer } from "@/components/evidence/useEvidenceDrawer";
import { getIds, setIds, clearIds } from "@/components/evidence/storage";
import DataReuseChips from "@/components/common/DataReuseChips";
import { PanelGroup, Panel, PanelResizeHandle } from "react-resizable-panels";
import { 
  useCreateWriterSession, 
  useWriterSession, 
  useUpdateWriterSession, 
  useAIWriterAssist, 
  useScoreContent, 
  useWriterTemplates 
} from "@/hooks/useApi";

const AIWriter = () => {
  const params = useParams();
  const projectId = parseInt(params.projectId as string);
  
  const [contentBrief, setContentBrief] = useState({
    title: "",
    keywords: "",
    contentType: "",
    tone: "",
    wordCount: 1000,
    audience: "",
    targetUrl: ""
  });
  const [editorContent, setEditorContent] = useState("");
  const [chatMessage, setChatMessage] = useState("");
  const [currentSessionId, setCurrentSessionId] = useState<string | null>(null);
  
  const { open } = useEvidenceDrawer();
  const { toast } = useToast();
  const [citationCount, setCitationCount] = useState(0);
  const citationKey = "aiwriter:evidence:default";
  const [deterministic, setDeterministic] = useState(false);
  const [leftTab, setLeftTab] = useState<"brief" | "research">("brief");
  const [rightTab, setRightTab] = useState<"assistant" | "outputs">("assistant");
  const [lastReferencesText, setLastReferencesText] = useState("");
  const DRAFT_KEY = "aiwriter:draft";
  const saveTimer = useRef<number | null>(null);
  
  // Backend hooks
  const createSession = useCreateWriterSession();
  const updateSession = useUpdateWriterSession();
  const aiAssist = useAIWriterAssist();
  const scoreContent = useScoreContent();
  const { data: session } = useWriterSession(currentSessionId || "");
  const { data: templates } = useWriterTemplates({ content_type: contentBrief.contentType });

  // Content scoring simulation
  const [contentScore, setContentScore] = useState(0);
  
  useEffect(() => {
    const content = editorContent.toLowerCase();
    const keywords = contentBrief.keywords.toLowerCase().split(',').map(k => k.trim()).filter(Boolean);
    let score = 0;
    
    // Basic scoring logic
    if (content.length > 100) score += 20;
    if (content.includes('# ') || content.includes('## ')) score += 15;
    if (keywords.some(k => content.includes(k))) score += 25;
    if (content.split(' ').length >= contentBrief.wordCount * 0.8) score += 20;
    if (content.includes('conclusion') || content.includes('summary')) score += 10;
    if (content.match(/\[.*\]\(.*\)/)) score += 10; // Has links
    
    setContentScore(Math.min(100, score));
  }, [editorContent, contentBrief.keywords, contentBrief.wordCount]);

  useEffect(() => {
    const ids = getIds(citationKey);
    setCitationCount(ids.length);
  }, []);

  // Hydrate citations from backend session when available
  useEffect(() => {
    if (session && Array.isArray(session.citations_used)) {
      try {
        const idsFromSession = (session.citations_used as Array<{ id: string }>).map((c) => c.id);
        setIds(citationKey, idsFromSession);
        setCitationCount(idsFromSession.length);
      } catch {}
    }
  }, [session]);

  // Ensure a writer session exists (lazy create on first persistence)
  const ensureSession = async (): Promise<string> => {
    if (currentSessionId) return currentSessionId;
    const payload = {
      title: contentBrief.title || "Untitled",
      content_type: contentBrief.contentType || "Blog Post",
      project_id: Number.isFinite(projectId) ? projectId : undefined,
      brief_content: JSON.stringify({
        keywords: contentBrief.keywords,
        tone: contentBrief.tone,
        audience: contentBrief.audience,
        target_url: contentBrief.targetUrl,
        word_count: contentBrief.wordCount,
      }),
    } as const;
    const created = await createSession.mutateAsync(payload);
    setCurrentSessionId(created.id);
    return created.id;
  };

  // Load draft on mount if editor is empty
  useEffect(() => {
    if (!editorContent) {
      const saved = localStorage.getItem(DRAFT_KEY);
      if (saved) {
        setEditorContent(saved);
        toast({ title: "Draft loaded", description: "Restored your last saved draft." });
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // Autosave with debounce
  useEffect(() => {
    if (saveTimer.current) window.clearTimeout(saveTimer.current);
    saveTimer.current = window.setTimeout(() => {
      try {
        localStorage.setItem(DRAFT_KEY, editorContent || "");
      } catch (e) {
        console.warn("Autosave failed:", e);
      }
    }, 500);
    return () => {
      if (saveTimer.current) window.clearTimeout(saveTimer.current);
    };
  }, [editorContent]);

  const saveDraft = () => {
    try {
      localStorage.setItem(DRAFT_KEY, editorContent || "");
      toast({ title: "Draft saved" });
    } catch {
      toast({ title: "Save failed", description: "Could not write to local storage." });
    }
  };

  const loadDraft = () => {
    const saved = localStorage.getItem(DRAFT_KEY);
    if (saved) {
      setEditorContent(saved);
      toast({ title: "Draft loaded" });
    } else {
      toast({ title: "No draft found", description: "Nothing in local storage to load." });
    }
  };

  const clearDraft = () => {
    localStorage.removeItem(DRAFT_KEY);
    toast({ title: "Draft cleared" });
  };

  const contentTypes = [
    "Blog Post",
    "Landing Page", 
    "Product Description",
    "Email Newsletter",
    "Social Media Post",
    "Press Release"
  ];

  const toneOptions = [
    "Professional",
    "Casual", 
    "Technical",
    "Friendly",
    "Authoritative",
    "Conversational"
  ];

  const audienceOptions = [
    "B2B Decision Makers",
    "Small Business Owners", 
    "Enterprise Clients",
    "General Consumers",
    "Tech Professionals",
    "Marketing Teams"
  ];

  const generateFirstDraft = () => {
    const mockContent = `# ${contentBrief.title || "Your Content Title"}

## Introduction

In today's competitive digital landscape, businesses need to leverage cutting-edge strategies to stay ahead. This comprehensive guide will walk you through the essential elements of modern ${contentBrief.keywords.split(',')[0] || 'digital marketing'}.

## Key Benefits

- Increased brand visibility and recognition
- Higher conversion rates and ROI
- Improved customer engagement and loyalty
- Enhanced competitive positioning

## Getting Started

To implement these strategies effectively, consider the following steps:

1. **Assessment**: Evaluate your current position
2. **Strategy**: Develop a comprehensive plan
3. **Implementation**: Execute with precision
4. **Optimization**: Continuously improve performance

## Best Practices

Focus on creating value for your audience while maintaining consistency across all touchpoints. Remember that authentic engagement builds lasting relationships.

## Conclusion

By following these guidelines and maintaining a ${contentBrief.tone.toLowerCase() || 'professional'} approach, you'll be well-positioned to achieve your goals in the ${contentBrief.audience || 'target market'}.`;

    setEditorContent(mockContent);
  };

  const sendChatMessage = () => {
    const msg = chatMessage.trim();
    if (!msg) return;
    setRightTab("assistant");
    const reply = `\n\n---\nAssistant Reply (mock)\n> ${msg}\n\nSuggestion:\n- Consider adding a concise introduction and include primary keyword in the first paragraph.`;
    setEditorContent((prev) => (prev ? prev + reply : reply.trimStart()));
    setChatMessage("");
  };

  return (
    <div className="h-full flex flex-col overflow-hidden">
      {/* Page Header */}
      <div className="px-6 py-4 border-b border-white/10">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <FileText className="h-8 w-8 text-primary" />
            <div>
              <PageTitle subtitle="Create and optimize content with AI assistance">AI Writer Studio</PageTitle>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2">
              <span className="text-sm font-medium">Content Score:</span>
              <div className="flex items-center gap-2">
                <Progress value={contentScore} className="w-20 h-2" />
                <span className="text-sm font-bold text-primary">{contentScore}/100</span>
              </div>
            </div>
            <Badge variant="outline" className="bg-green-500/20 border-green-500/50 text-green-400">
              {editorContent.split(' ').length} words
            </Badge>
            <Badge variant="outline" className={"border-white/20 " + (deterministic ? "bg-amber-500/20 text-amber-400" : "bg-white/5 text-muted-foreground")}>
              {deterministic ? "Deterministic" : "Stochastic"}
            </Badge>
            <Button variant="outline" className="glass-button" asChild aria-label="Open Reporting">
              <a href={`/${projectId}/reporting`}>Reporting</a>
            </Button>
          </div>
        </div>
      </div>

      {/* Three Panel Layout */}
      <div className="flex-1 overflow-hidden">
        <PanelGroup direction="horizontal" className="h-full">
          {/* Left Panel - Brief & Research */}
          <Panel defaultSize={25} minSize={20} maxSize={35}>
            <div className="h-full flex flex-col border-r border-white/10">
              <div className="p-4 border-b border-white/10">
                <Tabs value={leftTab} onValueChange={(v) => setLeftTab(v as "brief" | "research")}> 
                  <TabsList className="grid w-full grid-cols-2" aria-label="Left panel tabs">
                    <TabsTrigger value="brief" aria-label="Brief tab">Brief</TabsTrigger>
                    <TabsTrigger value="research" aria-label="Research tab">Research</TabsTrigger>
                  </TabsList>
                </Tabs>
              </div>
              
              <ScrollArea className="flex-1 p-4">
                <Tabs value={leftTab}>
                  <TabsContent value="brief" className="space-y-4 mt-0">
                    <div>
                      <label className="text-sm font-medium mb-2 block">Title</label>
                      <Input
                        placeholder="Enter your content title"
                        value={contentBrief.title}
                        onChange={(e) => setContentBrief({ ...contentBrief, title: e.target.value })}
                        className="glass-button"
                      />
                    </div>
                    <div>
                      <label className="text-sm font-medium mb-2 block">Target Keywords</label>
                      <Textarea
                        placeholder="Enter keywords separated by commas"
                        value={contentBrief.keywords}
                        onChange={(e) => setContentBrief({ ...contentBrief, keywords: e.target.value })}
                        className="glass-button min-h-[80px]"
                      />
                    </div>
                    <div>
                      <label className="text-sm font-medium mb-2 block">Target URL (optional)</label>
                      <Input
                        placeholder="/blog/your-post-url"
                        value={contentBrief.targetUrl}
                        onChange={(e) => setContentBrief({ ...contentBrief, targetUrl: e.target.value })}
                        className="glass-button"
                      />
                    </div>
                    <div>
                      <label className="text-sm font-medium mb-2 block">Content Type</label>
                      <Select onValueChange={(value) => setContentBrief({ ...contentBrief, contentType: value })}>
                        <SelectTrigger className="glass-button">
                          <SelectValue placeholder="Select content type" />
                        </SelectTrigger>
                        <SelectContent>
                          {contentTypes.map((type) => (
                            <SelectItem key={type} value={type}>{type}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <label className="text-sm font-medium mb-2 block">Tone & Style</label>
                      <Select onValueChange={(value) => setContentBrief({ ...contentBrief, tone: value })}>
                        <SelectTrigger className="glass-button">
                          <SelectValue placeholder="Select tone" />
                        </SelectTrigger>
                        <SelectContent>
                          {toneOptions.map((tone) => (
                            <SelectItem key={tone} value={tone}>{tone}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <label className="text-sm font-medium mb-2 block">Target Audience</label>
                      <Select onValueChange={(value) => setContentBrief({ ...contentBrief, audience: value })}>
                        <SelectTrigger className="glass-button">
                          <SelectValue placeholder="Select audience" />
                        </SelectTrigger>
                        <SelectContent>
                          {audienceOptions.map((audience) => (
                            <SelectItem key={audience} value={audience}>{audience}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    <div>
                      <label className="text-sm font-medium mb-2 block">Word Count: {contentBrief.wordCount}</label>
                      <input
                        type="range"
                        min="250"
                        max="5000"
                        value={contentBrief.wordCount}
                        onChange={(e) => setContentBrief({ ...contentBrief, wordCount: parseInt(e.target.value) })}
                        className="w-full"
                      />
                      <div className="flex justify-between text-xs text-muted-foreground">
                        <span>250</span>
                        <span>5000</span>
                      </div>
                    </div>
                    <Separator className="bg-white/10" />
                    <Button
                      onClick={generateFirstDraft}
                      className="w-full"
                      disabled={!contentBrief.title || !contentBrief.contentType}
                    >
                      <Sparkles size={16} className="mr-2" />
                      Generate First Draft
                    </Button>
                    <p className="text-xs text-muted-foreground">Fill out the brief above to activate</p>
                  </TabsContent>
                  
                  <TabsContent value="research" className="space-y-4 mt-0">
                    <Card className="glass-card border-white/10">
                      <CardHeader className="pb-2">
                        <CardTitle className="text-sm flex items-center gap-2">
                          <Search size={14} className="text-primary" />
                          SERP Insights
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-3 text-sm">
                        <div className="flex items-center justify-between">
                          <span>Top ranking pages</span>
                          <Badge variant="outline" className="text-xs">Fresh</Badge>
                        </div>
                        <div className="space-y-2">
                          <div className="p-2 bg-card/30 rounded text-xs">
                            "How to create content strategy" - 2,400 words avg
                          </div>
                          <div className="p-2 bg-card/30 rounded text-xs">
                            "Content marketing best practices" - includes video
                          </div>
                        </div>
                      </CardContent>
                    </Card>

                    <Card className="glass-card border-white/10">
                      <CardHeader className="pb-2">
                        <CardTitle className="text-sm flex items-center gap-2">
                          <Clock size={14} className="text-primary" />
                          Data Reuse
                        </CardTitle>
                      </CardHeader>
                      <CardContent>
                        <DataReuseChips
                          items={[
                            { id: "serp-snapshot", label: "SERP snapshot", ttlMinutes: 60, onRefresh: () => toast({ title: "Refreshed", description: "SERP data refreshed." }) },
                            { id: "gsc-signals", label: "GSC signals", ttlMinutes: 120, onRefresh: () => toast({ title: "Refreshed", description: "GSC data refreshed." }) },
                            { id: "competitor-analysis", label: "Competitor data", ttlMinutes: 180, onRefresh: () => toast({ title: "Refreshed", description: "Competitor data refreshed." }) },
                          ]}
                        />
                      </CardContent>
                    </Card>

                    <Card className="glass-card border-white/10">
                      <CardHeader className="pb-2">
                        <CardTitle className="text-sm flex items-center gap-2">
                          <Target size={14} className="text-primary" />
                          Prompt Macros
                        </CardTitle>
                      </CardHeader>
                      <CardContent className="space-y-2">
                        <Button variant="outline" size="sm" className="w-full justify-start glass-button text-xs">
                          Insert top_issues
                        </Button>
                        <Button variant="outline" size="sm" className="w-full justify-start glass-button text-xs">
                          Insert serp_snapshot
                        </Button>
                        <Button variant="outline" size="sm" className="w-full justify-start glass-button text-xs">
                          Insert brand_terms
                        </Button>
                        <Button variant="outline" size="sm" className="w-full justify-start glass-button text-xs">
                          Insert competitor_angles
                        </Button>
                      </CardContent>
                    </Card>
                  </TabsContent>
                </Tabs>
              </ScrollArea>
            </div>
          </Panel>

          <PanelResizeHandle className="w-1 bg-white/10 hover:bg-primary/50 transition-colors" />
          
          {/* Center Panel - Editor */}
          <Panel defaultSize={50} minSize={40}>
            <div className="h-full flex flex-col">
              {/* Editor Toolbar */}
              <div className="p-4 border-b border-white/10 bg-card/30">
                <div className="flex items-center justify-between mb-3">
                  <h2 className="text-lg font-semibold">Editor</h2>
                  <Button
                    variant={deterministic ? "default" : "outline"}
                    size="sm"
                    className="glass-button"
                    onClick={() => setDeterministic((d) => !d)}
                  >
                    {deterministic ? "Deterministic On" : "Deterministic Off"}
                  </Button>
                </div>
                
                {/* Scrollable Action Buttons */}
                <ScrollArea className="w-full">
                  <div className="flex gap-2 pb-2">
                    <Button
                      variant="outline"
                      size="sm"
                      className="glass-button whitespace-nowrap"
                      onClick={() =>
                        open(
                          [
                            { id: "serp-snippet", title: "SERP snippet for target keyword", source: "SERP", timestamp: new Date().toISOString(), ttlMinutes: 60 },
                            { id: "gsc-query", title: "GSC query performance screenshot", source: "GSC", timestamp: new Date().toISOString(), ttlMinutes: 120 },
                            { id: "competitor-quote", title: "Competitor insight excerpt", source: "Research", timestamp: new Date().toISOString(), ttlMinutes: 180 },
                          ],
                          {
                            title: "Cite from Evidence",
                            description: "Select sources to cite in your content.",
                            preselectIds: getIds(citationKey),
                            onAttach: (selected) => {
                              const existing = getIds(citationKey);
                              const merged = Array.from(new Set([...existing, ...selected.map((s) => s.id)]));
                              setIds(citationKey, merged);
                              setCitationCount(merged.length);
                              const refs = selected.map((s, idx) => `${idx + 1}. ${s.title} — ${s.source} (${new Date(s.timestamp).toLocaleDateString()})`).join('\n');
                              setLastReferencesText(refs);
                              setEditorContent((prev) => {
                                const header = "## References\n";
                                const hasRefs = /\n## References\n/i.test(prev);
                                if (hasRefs) {
                                  return prev.replace(/(## References\n)([\s\S]*)$/i, (_, head) => `${head}${refs}`);
                                }
                                const needsNewline = !/\n$/.test(prev);
                                return `${prev}${needsNewline ? '\n' : ''}\n${header}${refs}`;
                              });
                              // Persist citations to backend session
                              (async () => {
                                try {
                                  const sid = await ensureSession();
                                  await updateSession.mutateAsync({
                                    sessionId: sid,
                                    data: {
                                      citations_used: selected.map((s) => ({ id: s.id, title: s.title, source: s.source, timestamp: s.timestamp })),
                                    },
                                  });
                                  toast({ title: "Citations saved", description: `Persisted ${selected.length} citation(s) to session.` });
                                } catch (e) {
                                  toast({ title: "Citations saved locally", description: "Backend save failed; will remain in local draft.", variant: "destructive" });
                                }
                              })();
                            },
                          }
                        )
                      }
                    >
                      <Paperclip size={14} className="mr-1" /> Cite Evidence
                      {citationCount > 0 && <Badge variant="secondary" className="ml-1 text-xs">{citationCount}</Badge>}
                    </Button>
                    <Button variant="outline" size="sm" className="glass-button whitespace-nowrap">
                      <Zap size={14} className="mr-1" />
                      Improve
                    </Button>
                    <Button variant="outline" size="sm" className="glass-button whitespace-nowrap">
                      <TrendingUp size={14} className="mr-1" />
                      Expand
                    </Button>
                    <Button variant="outline" size="sm" className="glass-button whitespace-nowrap" onClick={saveDraft}>
                      <Save size={14} className="mr-1" />
                      Save
                    </Button>
                    <Button variant="outline" size="sm" className="glass-button whitespace-nowrap" onClick={loadDraft}>
                      Load Draft
                    </Button>
                    <Button size="sm" className="bg-primary hover:bg-primary/90 whitespace-nowrap">
                      <Share size={14} className="mr-1" />
                      Publish
                    </Button>
                  </div>
                </ScrollArea>
              </div>

              {/* Editor Area */}
              <div className="flex-1 p-6 overflow-hidden">
                <Textarea
                  placeholder="Your content will appear here after generating a first draft, or start typing to write from scratch..."
                  value={editorContent}
                  onChange={(e) => setEditorContent(e.target.value)}
                  className="h-full w-full resize-none border-0 bg-transparent text-base leading-relaxed focus:ring-0 focus:outline-none"
                />
              </div>
            </div>
          </Panel>

          <PanelResizeHandle className="w-1 bg-white/10 hover:bg-primary/50 transition-colors" />
          
          {/* Right Panel - AI Assistant & Outputs */}
          <Panel defaultSize={25} minSize={20} maxSize={35}>
            <div className="h-full flex flex-col border-l border-white/10">
              <div className="p-4 border-b border-white/10">
                <Tabs value={rightTab} onValueChange={(v) => setRightTab(v as "assistant" | "outputs")}> 
                  <TabsList className="grid w-full grid-cols-2" aria-label="Right panel tabs">
                    <TabsTrigger value="assistant" aria-label="Assistant tab">Assistant</TabsTrigger>
                    <TabsTrigger value="outputs" aria-label="Outputs tab">Outputs</TabsTrigger>
                  </TabsList>
                </Tabs>
              </div>
              
              <div className="flex-1 flex flex-col">
                <ScrollArea className="flex-1 p-4">
                  <Tabs value={rightTab}>
                    <TabsContent value="assistant" className="space-y-4 mt-0">
                      {/* Live Content Analysis */}
                      <Card className="glass-card border-white/10">
                        <CardHeader className="pb-2">
                          <CardTitle className="text-sm flex items-center gap-2">
                            <BarChart3 size={14} className="text-primary" />
                            Live Analysis
                          </CardTitle>
                        </CardHeader>
                        <CardContent className="space-y-3 text-sm">
                          <div className="flex justify-between">
                            <span>SEO Optimization</span>
                            <span className="text-green-400">Good</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Readability</span>
                            <span className="text-yellow-400">Fair</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Brand Voice</span>
                            <span className="text-green-400">On-brand</span>
                          </div>
                          <div className="flex justify-between">
                            <span>Internal Links</span>
                            <span className="text-red-400">Missing</span>
                          </div>
                        </CardContent>
                      </Card>

                      {/* Quick Actions */}
                      <Card className="glass-card border-white/10">
                        <CardHeader className="pb-2">
                          <CardTitle className="text-sm flex items-center gap-2">
                            <Lightbulb size={14} className="text-primary" />
                            Suggestions
                          </CardTitle>
                        </CardHeader>
                        <CardContent className="space-y-2">
                          <Button variant="outline" size="sm" className="w-full justify-start glass-button text-xs">
                            Add introduction paragraph
                          </Button>
                          <Button variant="outline" size="sm" className="w-full justify-start glass-button text-xs">
                            Suggest internal links
                          </Button>
                          <Button variant="outline" size="sm" className="w-full justify-start glass-button text-xs">
                            Improve keyword density
                          </Button>
                          <Button variant="outline" size="sm" className="w-full justify-start glass-button text-xs">
                            Add call-to-action
                          </Button>
                        </CardContent>
                      </Card>
                    </TabsContent>
                    
                    <TabsContent value="outputs" className="space-y-4 mt-0">
                      <Card className="glass-card border-white/10">
                        <CardHeader className="pb-2">
                          <CardTitle className="text-sm">Generated Assets</CardTitle>
                        </CardHeader>
                        <CardContent className="space-y-3 text-sm">
                          <div className="p-2 bg-card/30 rounded">
                            <div className="font-medium mb-1">Meta Description</div>
                            <div className="text-muted-foreground text-xs">Auto-generated from content</div>
                          </div>
                          <div className="p-2 bg-card/30 rounded">
                            <div className="font-medium mb-1">Schema.org JSON-LD</div>
                            <div className="text-muted-foreground text-xs">Article markup ready</div>
                          </div>
                          <div className="p-2 bg-card/30 rounded">
                            <div className="font-medium mb-1">Social Variants</div>
                            <div className="text-muted-foreground text-xs">LinkedIn, Twitter, Facebook</div>
                          </div>
                        </CardContent>
                      </Card>
                    </TabsContent>
                  </Tabs>
                </ScrollArea>

                {/* Chat Interface */}
                <div className="p-4 border-t border-white/10">
                  <div className="flex gap-2">
                    <Input
                      placeholder="Ask about your content..."
                      value={chatMessage}
                      onChange={(e) => setChatMessage(e.target.value)}
                      onKeyPress={(e) => e.key === 'Enter' && sendChatMessage()}
                      className="glass-button text-sm"
                    />
                    <Button 
                      onClick={sendChatMessage} 
                      disabled={!chatMessage.trim()}
                      size="icon"
                      className="bg-primary hover:bg-primary/90"
                      aria-label="Send chat message"
                    >
                      <Send size={14} />
                    </Button>
                  </div>
                </div>
              </div>
            </div>
          </Panel>
        </PanelGroup>
      </div>
    </div>
  );
};

export default AIWriter;
