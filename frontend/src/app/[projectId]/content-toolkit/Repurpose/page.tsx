"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useParams } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useToast } from "@/components/ui/use-toast";
import { useContentRepurposeJobs, useCreateContentRepurposeJob, useEstimateRepurposeCredits } from "@/hooks/useApi";
import type { ContentRepurposingJobCreate, ContentRepurposingJobResponse, OutputConfig } from "@/lib/api";
import { useDashboardEvents } from "@/lib/sse";

const RepurposePage = () => {
  const params = useParams<{ projectId: string }>();
  const projectId = useMemo(() => {
    const raw = params?.projectId;
    const n = Number(raw);
    return Number.isFinite(n) ? n : undefined;
  }, [params]);

  const { toast } = useToast();

  // Create form state
  const [title, setTitle] = useState("");
  const [sourceContent, setSourceContent] = useState("");
  const [tone, setTone] = useState("professional");
  const [outputs, setOutputs] = useState<OutputConfig[]>([{ type: "social_post", tone: "professional" }]);
  const [estimating, setEstimating] = useState(false);
  const [estimate, setEstimate] = useState<{ estimated_credits?: number; can_afford?: boolean; available_credits?: number } | null>(null);

  // Data
  const { data: jobs } = useContentRepurposeJobs(projectId || 0, { limit: 20, offset: 0 });
  const { mutateAsync: createJob, isPending: creating } = useCreateContentRepurposeJob();
  const { mutateAsync: estimateCredits } = useEstimateRepurposeCredits();

  // SSE for progress (via dashboard SSE user stream). We'll filter by correlation_id for jobs seen in the list.
  const [liveUpdates, setLiveUpdates] = useState<Record<number, { stage?: string; completed?: number; total?: number; credits_used?: number }>>({});
  // Ticket-based SSE (no Authorization header required for EventSource)
  const dashboardSSE = useDashboardEvents(String(projectId || ""), { autoConnect: Boolean(projectId) });
  useEffect(() => {
    type RepurposeEventPayload = {
      job_id?: number;
      stage?: string;
      completed?: number;
      total?: number;
      credits_used?: number;
    };
    const evt = dashboardSSE.lastEvent;
    if (!evt) return;
    const data = (evt.data || {}) as RepurposeEventPayload;
    const jobId = data.job_id;
    if (!jobId) return;
    if (evt.event === "STAGE_CHANGED") {
      setLiveUpdates((prev) => ({ ...prev, [jobId]: { ...(prev[jobId] || {}), stage: data.stage } }));
    } else if (evt.event === "REPURPOSE_PROGRESS") {
      setLiveUpdates((prev) => ({ ...prev, [jobId]: { ...(prev[jobId] || {}), completed: data.completed, total: data.total, credits_used: data.credits_used } }));
    } else if (evt.event === "REPURPOSE_COMPLETED") {
      setLiveUpdates((prev) => ({ ...prev, [jobId]: { ...(prev[jobId] || {}), stage: "completed" } }));
    } else if (evt.event === "REPURPOSE_FAILED") {
      setLiveUpdates((prev) => ({ ...prev, [jobId]: { ...(prev[jobId] || {}), stage: "failed" } }));
    }
  }, [dashboardSSE.lastEvent]);

  const addOutput = () => setOutputs((arr) => [...arr, { type: "social_post", tone }]);
  const updateOutput = (idx: number, key: keyof OutputConfig, value: any) => {
    setOutputs((arr) => arr.map((o, i) => (i === idx ? { ...o, [key]: value } : o)));
  };
  const removeOutput = (idx: number) => setOutputs((arr) => arr.filter((_, i) => i !== idx));

  const onEstimate = async () => {
    if (!sourceContent.trim() || outputs.length === 0) return;
    setEstimating(true);
    try {
      const payload = { source_content: sourceContent, target_outputs: outputs } as ContentRepurposingJobCreate;
      const resp = await estimateCredits(payload);
      const data = resp.data as any;
      setEstimate({ estimated_credits: data.estimated_credits, can_afford: data.can_afford, available_credits: data.available_credits });
    } catch {
      toast({ title: "Estimate failed", description: "Please try again", variant: "destructive" });
    } finally {
      setEstimating(false);
    }
  };

  const onCreate = async () => {
    if (!projectId || !title.trim() || !sourceContent.trim() || outputs.length === 0) return;
    try {
      const data: ContentRepurposingJobCreate = {
        title: title.trim(),
        source_content: sourceContent,
        source_type: "text",
        target_outputs: outputs,
        generation_config: { tone },
      };
      const resp = await createJob({ projectId, data });
      const job = (resp.data as unknown) as ContentRepurposingJobResponse;
      toast({ title: "Job created", description: `#${job.id} ${job.title}` });
      setTitle("");
      setSourceContent("");
      setOutputs([{ type: "social_post", tone }]);
      setEstimate(null);
    } catch {
      toast({ title: "Create failed", description: "Please try again", variant: "destructive" });
    }
  };

  return (
    <div className="p-6 md:p-8 space-y-6 animate-fade-in">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-3xl font-bold text-primary">Content Repurpose</h1>
          <p className="text-muted-foreground mt-2">Create jobs to repurpose source content into multiple outputs with staged orchestration.</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Create Form */}
        <Card className="lg:col-span-1">
          <CardHeader>
            <CardTitle className="text-sm">Create Job</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="text-xs text-muted-foreground">Title</label>
              <Input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Campaign repurpose #1" />
            </div>
            <div>
              <label className="text-xs text-muted-foreground">Source Content</label>
              <Textarea rows={6} value={sourceContent} onChange={(e) => setSourceContent(e.target.value)} placeholder="Paste source text..." />
            </div>
            <div>
              <label className="text-xs text-muted-foreground">Tone</label>
              <Select value={tone} onValueChange={setTone}>
                <SelectTrigger className="w-full"><SelectValue placeholder="Tone" /></SelectTrigger>
                <SelectContent>
                  <SelectItem value="professional">Professional</SelectItem>
                  <SelectItem value="casual">Casual</SelectItem>
                  <SelectItem value="formal">Formal</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <div className="text-xs text-muted-foreground">Outputs</div>
              {outputs.map((o, idx) => (
                <div key={idx} className="flex items-center gap-2">
                  <Select value={o.type} onValueChange={(v) => updateOutput(idx, 'type', v)}>
                    <SelectTrigger className="w-40"><SelectValue placeholder="Type" /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="social_post">Social post</SelectItem>
                      <SelectItem value="email_subject">Email subject</SelectItem>
                      <SelectItem value="email_body">Email body</SelectItem>
                      <SelectItem value="ad_copy">Ad copy</SelectItem>
                      <SelectItem value="blog_post">Blog post</SelectItem>
                      <SelectItem value="video_script">Video script</SelectItem>
                      <SelectItem value="press_release">Press release</SelectItem>
                      <SelectItem value="newsletter">Newsletter</SelectItem>
                    </SelectContent>
                  </Select>
                  <Select value={o.tone || tone} onValueChange={(v) => updateOutput(idx, 'tone', v)}>
                    <SelectTrigger className="w-32"><SelectValue placeholder="Tone" /></SelectTrigger>
                    <SelectContent>
                      <SelectItem value="professional">Professional</SelectItem>
                      <SelectItem value="casual">Casual</SelectItem>
                      <SelectItem value="formal">Formal</SelectItem>
                    </SelectContent>
                  </Select>
                  <Button variant="ghost" size="sm" onClick={() => removeOutput(idx)}>Remove</Button>
                </div>
              ))}
              <Button variant="outline" size="sm" onClick={addOutput}>Add Output</Button>
            </div>

            <div className="flex items-center gap-2">
              <Button variant="secondary" onClick={onEstimate} disabled={estimating || !sourceContent.trim() || outputs.length === 0}>
                {estimating ? "Estimating..." : "Estimate Credits"}
              </Button>
              {estimate && (
                <div className="text-xs text-muted-foreground">
                  Est: {estimate.estimated_credits?.toFixed(2)} · Available: {estimate.available_credits} · {estimate.can_afford ? "OK" : "Insufficient"}
                </div>
              )}
            </div>

            <Button onClick={onCreate} disabled={!projectId || creating || !title.trim() || !sourceContent.trim() || outputs.length === 0}>
              {creating ? "Creating..." : "Create Job"}
            </Button>
          </CardContent>
        </Card>

        {/* Jobs List */}
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-sm">Recent Jobs</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-2">
              {(jobs || []).map((job) => {
                const live = liveUpdates[job.id] || {};
                const stage = live.stage || job.status;
                const progress = live.total ? Math.round(((live.completed || 0) / (live.total || 1)) * 100) : (job.total_outputs ? Math.round(((job.completed_outputs || 0) / (job.total_outputs || 1)) * 100) : 0);
                return (
                  <div key={job.id} className="p-3 border rounded-lg flex items-center justify-between">
                    <div className="min-w-0">
                      <div className="font-medium truncate">#{job.id} · {job.title}</div>
                      <div className="text-xs text-muted-foreground">Stage: {stage} · Outputs: {job.completed_outputs}/{job.total_outputs} · Credits: {job.consumed_credits ?? 0}</div>
                    </div>
                    <div className="w-48">
                      <div className="w-full bg-muted rounded h-2">
                        <div className="bg-primary h-2 rounded" style={{ width: `${progress}%` }} />
                      </div>
                      <div className="text-right text-xs text-muted-foreground mt-1">{progress}%</div>
                    </div>
                  </div>
                );
              })}
              {(!jobs || jobs.length === 0) && (
                <div className="text-sm text-muted-foreground">No jobs yet</div>
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default RepurposePage;
