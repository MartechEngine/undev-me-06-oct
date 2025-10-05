"use client";

import React, { useCallback, useEffect, useState } from "react";
import PageTitle from "@/components/common/PageTitle";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Separator } from "@/components/ui/separator";
import { FileText, Download, Eye, RefreshCw, Zap, CheckCircle, Trash2, History as HistoryIcon } from "lucide-react";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import { useRouteParams } from "@/lib/useRouteParams";
import { usePrimaryDomain } from "@/hooks/useProjects";
import { useGenerateLlmTxt } from "@/hooks/useApi";
import type { AxiosResponse } from "axios";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";

interface LlmTxtResponse {
  project_id: number;
  domain: string;
  content: string;
  provider?: string;
  updated_at: string;
}

interface LlmTxtHistoryItem {
  id: string;
  domain: string;
  provider?: string;
  updatedAt: string;
  content: string;
}

const LLMTxtGenerator = () => {
  const [llmContent, setLlmContent] = useState(`# Company Overview
We are a leading SaaS platform focused on AI-powered SEO optimization.

# Products & Services
- Digital Command Score (DCS) Analysis
- AI Citation Score (ACS) Optimization
- Comprehensive SEO Toolkit
- Content Strategy Platform

# Key Features
- Real-time site auditing
- AI-powered recommendations
- Competitive analysis
- Content optimization

# Contact Information
Website: https://example.com
Support: support@example.com`);

  const { projectId } = useRouteParams<{ projectId: string }>();
  const projectIdNum = Number(projectId || 0);
  const primaryDomain = usePrimaryDomain(projectIdNum || 0);
  const [domain, setDomain] = useState("");
  const [history, setHistory] = useState<LlmTxtHistoryItem[]>([]);
  const generate = useGenerateLlmTxt();

  const historyKey = projectIdNum ? `llm_txt_history_${projectIdNum}` : undefined;

  useEffect(() => {
    if (!historyKey || typeof window === "undefined") return;
    try {
      const raw = window.localStorage.getItem(historyKey);
      if (raw) {
        const parsed = JSON.parse(raw) as LlmTxtHistoryItem[];
        setHistory(Array.isArray(parsed) ? parsed : []);
      } else {
        setHistory([]);
      }
    } catch {
      setHistory([]);
    }
  }, [historyKey]);

  const persistHistory = useCallback(
    (items: LlmTxtHistoryItem[]) => {
      if (!historyKey || typeof window === "undefined") return;
      window.localStorage.setItem(historyKey, JSON.stringify(items));
    },
    [historyKey]
  );

  useEffect(() => {
    if (!domain && primaryDomain) {
      setDomain(primaryDomain);
    }
  }, [primaryDomain, domain]);

  // Load backend drafts (preferred) and map to local UI shape
  const draftsQuery = useQuery({
    queryKey: ["llm-txt-drafts", projectIdNum],
    queryFn: async () => (await api.dcs.listLlmTxtDrafts(projectIdNum, 10)).data,
    enabled: !!projectIdNum,
    staleTime: 30_000,
  });

  useEffect(() => {
    const resp = draftsQuery.data as { drafts?: Array<{ draft_id: string; domain?: string; provider?: string | null; updated_at: string; content: string }> } | undefined;
    if (resp && Array.isArray(resp.drafts)) {
      const items: LlmTxtHistoryItem[] = resp.drafts.map((d) => ({
        id: d.draft_id,
        domain: d.domain || "",
        provider: d.provider || undefined,
        updatedAt: d.updated_at,
        content: d.content,
      }));
      setHistory(items);
    }
  }, [draftsQuery.data]);

  const appendHistory = useCallback(
    (entry: LlmTxtHistoryItem) => {
      setHistory((prev) => {
        const next = [entry, ...prev].slice(0, 10);
        persistHistory(next);
        return next;
      });
    },
    [persistHistory]
  );

  const handleLoadHistory = useCallback((item: LlmTxtHistoryItem) => {
    setLlmContent(item.content);
    if (item.domain) {
      setDomain(item.domain);
    }
    toast.success("Loaded saved llm.txt draft");
  }, []);

  const handleRemoveHistory = useCallback(
    async (item: LlmTxtHistoryItem) => {
      try {
        if (projectIdNum) {
          await api.dcs.deleteLlmTxtDraft(projectIdNum, item.id);
          await draftsQuery.refetch();
          toast.success("Draft deleted");
          return;
        }
      } catch {
        // Fall back to client-side removal
      }
      setHistory((prev) => {
        const next = prev.filter((h) => h.id !== item.id);
        persistHistory(next);
        return next;
      });
    },
    [persistHistory, projectIdNum, draftsQuery]
  );

  const downloadContent = useCallback((content: string, fileDomain?: string) => {
    const blob = new Blob([content], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = fileDomain ? `llm-${fileDomain.replace(/[^a-zA-Z0-9-_.]/g, "-")}.txt` : "llm.txt";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }, []);

  const handleGenerate = async () => {
    try {
      if (!projectIdNum) {
        toast.error("Missing project context");
        return;
      }
      const response = (await generate.mutateAsync({
        projectId: projectIdNum,
        domain: domain?.trim() || undefined,
      })) as AxiosResponse<LlmTxtResponse> | LlmTxtResponse;

      // DEBUG: Log the response to see what we're getting
      console.log('[LLM.txt Debug] Raw response:', response);
      
      const payload: LlmTxtResponse = "data" in response ? response.data : response;
      console.log('[LLM.txt Debug] Payload:', payload);
      
      const content = payload.content ?? "";
      console.log('[LLM.txt Debug] Content length:', content.length);
      
      if (content && content.trim().length > 0) {
        setLlmContent(content);
        console.log('[LLM.txt Debug] Content set successfully');
      } else {
        console.error('[LLM.txt Debug] Empty content received');
        toast.error("LLM.txt generation returned empty content. Please try again.");
        return;
      }

      // Persist to backend drafts
      try {
        const saved = await api.dcs.saveLlmTxtDraft(projectIdNum, {
          domain: payload.domain ?? domain ?? primaryDomain ?? undefined,
          content,
        });
        const d = saved.data;
        if (d && d.draft_id) {
          appendHistory({
            id: d.draft_id,
            domain: d.domain || payload.domain || domain || primaryDomain || "",
            provider: d.provider || payload.provider,
            updatedAt: d.updated_at || new Date().toISOString(),
            content,
          });
          // Refresh from backend to ensure canonical list
          draftsQuery.refetch();
        }
      } catch {
        // Fallback to local storage if backend save fails
        const historyEntry: LlmTxtHistoryItem = {
          id: `${payload.updated_at ?? new Date().toISOString()}-${Math.random().toString(36).slice(2, 10)}`,
          domain: payload.domain ?? domain ?? primaryDomain ?? "",
          provider: payload.provider,
          updatedAt: payload.updated_at ?? new Date().toISOString(),
          content: content,
        };
        appendHistory(historyEntry);
      }
      toast.success("LLM.txt generated successfully!");
    } catch (e: unknown) {
      // Surface backend diagnostics when available (e.g., 502 with detail)
      try {
        const err = e as { response?: { status?: number; data?: unknown } };
        if (err?.response?.status && err.response.status >= 400) {
          const d = err.response.data as { detail?: unknown } | undefined;
          const detailObj = (d && typeof d === 'object' && 'detail' in d) ? (d as { detail?: unknown }).detail : undefined;
          if (detailObj && typeof detailObj === 'object') {
            const det = detailObj as { message?: string; provider?: string; elapsed_ms?: number; size?: number };
            const parts: string[] = [];
            if (det.message) parts.push(det.message);
            if (det.provider) parts.push(`provider: ${det.provider}`);
            if (typeof det.elapsed_ms === 'number') parts.push(`elapsed: ${det.elapsed_ms}ms`);
            if (typeof det.size === 'number') parts.push(`size: ${det.size}`);
            toast.error(parts.join(' · ') || 'Failed to generate LLM.txt');
            return;
          }
        }
      } catch {}
      const message = e instanceof Error ? e.message : 'Failed to generate LLM.txt';
      toast.error(message);
    }
  };

  const handlePreview = () => {
    const blob = new Blob([llmContent], { type: "text/plain" });
    const url = URL.createObjectURL(blob);
    window.open(url, "_blank");
  };

  const handleDownload = () => {
    downloadContent(llmContent, domain || primaryDomain || undefined);
    toast.success("LLM.txt downloaded successfully!");
  };

  const handleDownloadHistory = useCallback(
    (item: LlmTxtHistoryItem) => {
      downloadContent(item.content, item.domain || undefined);
    },
    [downloadContent]
  );

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <PageTitle subtitle="Create AI-optimized instructions for better search visibility">
            LLM.txt Generator
          </PageTitle>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="secondary" className="glass-card">
            <Zap size={14} className="mr-1" />
            AI-Powered
          </Badge>
          <Badge variant="outline" className="border-emerald-500/50 text-emerald-400">
            <CheckCircle size={14} className="mr-1" />
            ACS Optimized
          </Badge>
        </div>
      </div>

      <Tabs defaultValue="editor" className="space-y-6">
        <TabsList className="glass-nav">
          <TabsTrigger value="editor">Editor</TabsTrigger>
          <TabsTrigger value="recommendations">AI Recommendations</TabsTrigger>
          <TabsTrigger value="validation">Validation</TabsTrigger>
        </TabsList>

        <TabsContent value="editor" className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 space-y-4">
              <Card className="glass-card border-white/10">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <FileText size={20} />
                    LLM.txt Content
                  </CardTitle>
                  <CardDescription>
                    Define how AI crawlers should understand your site
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
                    <div className="md:col-span-2">
                      <label className="text-sm font-medium mb-1 block">Domain (optional override)</label>
                      <Input
                        value={domain}
                        onChange={(e) => setDomain(e.target.value)}
                        placeholder={primaryDomain || "example.com"}
                        aria-label="Domain override"
                      />
                      <p className="text-xs text-muted-foreground mt-1">Defaults to your project's primary domain.</p>
                    </div>
                    <div className="flex items-end">
                      <Button 
                        onClick={handleGenerate} 
                        disabled={generate.isPending || !projectIdNum}
                        className="glass-button w-full"
                        aria-label={generate.isPending ? 'Generating llm.txt' : 'Generate llm.txt'}
                      >
                        {generate.isPending ? (
                          <>
                            <RefreshCw size={16} className="mr-2 animate-spin" />
                            Generating...
                          </>
                        ) : (
                          <>
                            <Zap size={16} className="mr-2" />
                            AI Generate
                          </>
                        )}
                      </Button>
                    </div>
                  </div>
                  <Textarea
                    value={llmContent}
                    onChange={(e) => setLlmContent(e.target.value)}
                    className="min-h-[400px] font-mono text-sm glass-button"
                    placeholder="Enter your LLM.txt content..."
                  />
                </CardContent>
              </Card>

              <div className="flex items-center gap-3">
                <Button variant="outline" onClick={handlePreview} className="glass-button">
                  <Eye size={16} className="mr-2" />
                  Preview
                </Button>
                <Button variant="outline" onClick={handleDownload} className="glass-button">
                  <Download size={16} className="mr-2" />
                  Download
                </Button>
              </div>
            </div>

            <div className="space-y-4">
              <Card className="glass-card border-white/10">
                <CardHeader>
                  <CardTitle className="text-lg">Best Practices</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-sm">
                  <div className="space-y-2">
                    <h4 className="font-medium text-primary">Structure Guidelines</h4>
                    <ul className="space-y-1 text-muted-foreground">
                      <li>• Use clear section headers</li>
                      <li>• Keep descriptions concise</li>
                      <li>• Include key entities</li>
                      <li>• Specify core products/services</li>
                    </ul>
                  </div>
                  <Separator />
                  <div className="space-y-2">
                    <h4 className="font-medium text-primary">Content Tips</h4>
                    <ul className="space-y-1 text-muted-foreground">
                      <li>• Use primary keywords naturally</li>
                      <li>• Include contact information</li>
                      <li>• Mention key differentiators</li>
                      <li>• Update regularly</li>
                    </ul>
                  </div>
                </CardContent>
              </Card>

              <Card className="glass-card border-white/10">
                <CardHeader>
                  <CardTitle className="text-lg">Quick Stats</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-sm">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Characters:</span>
                    <span className="font-medium">{llmContent.length}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Lines:</span>
                    <span className="font-medium">{llmContent.split('\n').length}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Sections:</span>
                    <span className="font-medium">{(llmContent.match(/^#/gm) || []).length}</span>
                  </div>
                </CardContent>
              </Card>

              <Card className="glass-card border-white/10">
                <CardHeader className="flex items-center justify-between">
                  <div>
                    <CardTitle className="text-lg flex items-center gap-2">
                      <HistoryIcon className="h-4 w-4" />
                      Saved Drafts
                    </CardTitle>
                    <CardDescription>Latest AI-generated `llm.txt` versions (max 10)</CardDescription>
                  </div>
                </CardHeader>
                <CardContent className="space-y-3 text-sm">
                  {history.length === 0 ? (
                    <div className="rounded border border-dashed border-white/10 p-4 text-center text-muted-foreground">
                      No saved drafts yet. Generate `llm.txt` to populate history.
                    </div>
                  ) : (
                    <div className="space-y-3">
                      {history.map((item) => (
                        <div
                          key={item.id}
                          className="space-y-2 rounded-lg border border-white/10 bg-background/40 p-3"
                        >
                          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                            <div className="space-y-1">
                              <div className="font-medium">
                                {item.domain || primaryDomain || "llm.txt draft"}
                              </div>
                              <div className="text-xs text-muted-foreground">
                                {new Date(item.updatedAt).toLocaleString()}
                              </div>
                            </div>
                            <div className="flex flex-wrap items-center gap-2">
                              {item.provider && (
                                <Badge variant="outline" className="text-xs">
                                  Provider: {item.provider}
                                </Badge>
                              )}
                            </div>
                          </div>
                          <div className="flex flex-wrap items-center gap-2">
                            <Button size="sm" variant="outline" onClick={() => handleLoadHistory(item)}>
                              Load
                            </Button>
                            <Button size="sm" variant="ghost" onClick={() => handleDownloadHistory(item)}>
                              <Download className="h-4 w-4 mr-1" />
                              Download
                            </Button>
                            <Button
                              size="sm"
                              variant="ghost"
                              className="text-destructive"
                              onClick={() => handleRemoveHistory(item)}
                              aria-label="Remove saved draft"
                            >
                              <Trash2 className="h-4 w-4" />
                            </Button>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          </div>
        </TabsContent>

        <TabsContent value="recommendations" className="space-y-6">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>AI Recommendations</CardTitle>
              <CardDescription>
                Based on your ACS analysis and competitor data
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-3">
                <div className="p-4 rounded-lg bg-blue-500/10 border border-blue-500/20">
                  <h4 className="font-medium text-blue-400 mb-2">Missing Product Information</h4>
                  <p className="text-sm text-muted-foreground">
                    Consider adding more specific product details and use cases to help AI understand your offerings better.
                  </p>
                </div>
                <div className="p-4 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                  <h4 className="font-medium text-yellow-400 mb-2">Entity Definitions</h4>
                  <p className="text-sm text-muted-foreground">
                    Add definitions for key terms like "DCS" and "ACS" to improve AI comprehension.
                  </p>
                </div>
                <div className="p-4 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
                  <h4 className="font-medium text-emerald-400 mb-2">Competitive Advantage</h4>
                  <p className="text-sm text-muted-foreground">
                    Highlight unique features that differentiate you from competitors in the market.
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="validation" className="space-y-6">
          <Card className="glass-card border-white/10">
            <CardHeader>
              <CardTitle>Validation Results</CardTitle>
              <CardDescription>
                Compliance check against LLM.txt standards
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
                  <div className="flex items-center gap-2">
                    <CheckCircle size={16} className="text-emerald-400" />
                    <span className="font-medium">Structure Format</span>
                  </div>
                  <Badge variant="outline" className="border-emerald-500/50 text-emerald-400">Valid</Badge>
                </div>
                <div className="flex items-center justify-between p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20">
                  <div className="flex items-center gap-2">
                    <CheckCircle size={16} className="text-emerald-400" />
                    <span className="font-medium">Content Length</span>
                  </div>
                  <Badge variant="outline" className="border-emerald-500/50 text-emerald-400">Optimal</Badge>
                </div>
                <div className="flex items-center justify-between p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                  <div className="flex items-center gap-2">
                    <RefreshCw size={16} className="text-yellow-400" />
                    <span className="font-medium">Entity Coverage</span>
                  </div>
                  <Badge variant="outline" className="border-yellow-500/50 text-yellow-400">Needs Work</Badge>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default LLMTxtGenerator;