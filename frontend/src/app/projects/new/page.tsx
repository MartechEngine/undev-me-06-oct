"use client";

import React, { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { useCreateProject } from "@/hooks/useProjects";
import { projectsApi } from "@/lib/api/projects";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Separator } from "@/components/ui/separator";
import { useToast } from "@/components/ui/use-toast";
import { cn } from "@/lib/utils";
import { sanitizeText } from "@/lib/validation";
import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Globe,
  Loader2,
  Target,
  AlertTriangle,
} from "lucide-react";

const MAX_COMPETITORS = 4;
const WIZARD_STEPS = 4;

type WizardStep = 0 | 1 | 2 | 3;

type IndustryOption = {
  value: string;
  label: string;
};

const industryOptions: IndustryOption[] = [
  { value: "digital_marketing", label: "Digital Marketing" },
  { value: "saas", label: "SaaS" },
  { value: "ecommerce", label: "E-commerce" },
  { value: "finance", label: "Finance" },
  { value: "healthcare", label: "Healthcare" },
  { value: "agency", label: "Agency" },
  { value: "education", label: "Education" },
  { value: "other", label: "Other" },
];

const stepTitles = [
  "Project basics",
  "Primary domain",
  "Competitors",
  "Review",
];

const stepDescriptions = [
  "Name your project and pick the industry lens",
  "Confirm the canonical domain for all scans",
  "Add competitor domains for tracking (optional)",
  "Review and launch your multi-domain project",
];

const normalizeDomain = (value: string) => {
  const trimmed = sanitizeText(value.trim().toLowerCase(), 255);
  return trimmed.replace(/^https?:\/\//, "");
};

const isValidDomain = (value: string) => {
  const domain = normalizeDomain(value);
  if (!domain) return false;
  return /^[a-z0-9.-]+\.[a-z]{2,}$/i.test(domain);
};

const staticSuggestions = [
  { domain: "spyfu.com", confidence: 0.82 },
  { domain: "screamingfrog.co.uk", confidence: 0.78 },
  { domain: "semrush.com", confidence: 0.75 },
  { domain: "ahrefs.com", confidence: 0.72 },
  { domain: "moz.com", confidence: 0.69 },
  { domain: "majestic.com", confidence: 0.66 },
];

const ProjectCreateWizardPage: React.FC = () => {
  const router = useRouter();
  const { toast } = useToast();

  const [step, setStep] = useState<WizardStep>(0);
  const [projectName, setProjectName] = useState("");
  const [industry, setIndustry] = useState("digital_marketing");
  const [primaryDomain, setPrimaryDomain] = useState("");
  const [competitors, setCompetitors] = useState<string[]>([]);
  const [newCompetitor, setNewCompetitor] = useState("");

  const createProject = useCreateProject();

  const canProceedStep0 = projectName.trim().length >= 3;
  // Primary domain is mandatory
  const canProceedStep1 = isValidDomain(primaryDomain);
  const isFinalStep = step === (WIZARD_STEPS - 1);
  const isSubmitting = createProject.isPending;
  const progressValue = ((step + 1) / WIZARD_STEPS) * 100;

  const competitorBadges = useMemo(() => competitors.map((domain, idx) => (
    <div key={domain} className="flex items-center justify-between rounded-md border p-3 glass-button">
      <div className="flex items-center gap-2">
        <Globe className="h-4 w-4 text-primary" />
        <div>
          <div className="text-sm font-medium">{domain}</div>
          <div className="text-xs text-muted-foreground">Competitor #{idx + 1}</div>
        </div>
      </div>
      <Button
        type="button"
        variant="ghost"
        size="sm"
        onClick={() => handleRemoveCompetitor(domain)}
      >
        Remove
      </Button>
    </div>
  )), [competitors]);

  function handleRemoveCompetitor(domain: string) {
    setCompetitors((prev) => prev.filter((item) => item !== domain));
  }

  function handleAddCompetitor(rawDomain: string) {
    const domain = normalizeDomain(rawDomain);
    if (!domain) return;
    if (!isValidDomain(domain)) {
      toast({ title: "Invalid domain", description: "Enter a domain like competitor.com" });
      return;
    }
    if (competitors.includes(domain)) {
      toast({ title: "Duplicate domain", description: `${domain} is already linked.` });
      return;
    }
    if (competitors.length >= MAX_COMPETITORS) {
      toast({ title: "Limit reached", description: `You can link up to ${MAX_COMPETITORS} competitor domains.` });
      return;
    }
    setCompetitors((prev) => [...prev, domain]);
    setNewCompetitor("");
  }

  const handleNext = async () => {
    if (step === 0 && !canProceedStep0) {
      toast({ title: "Project name required", description: "Enter at least 3 characters." });
      return;
    }
    if (step === 1 && !canProceedStep1) {
      toast({ title: "Primary domain required", description: "Provide a valid domain like example.com" });
      return;
    }
    if (step === 2 && competitors.length > MAX_COMPETITORS) {
      toast({ title: "Competitor limit", description: `Maximum ${MAX_COMPETITORS} competitor domains allowed.` });
      return;
    }
    if (isFinalStep) {
      await handleSubmit();
      return;
    }
    setStep((prev) => (Math.min(prev + 1, 3) as WizardStep));
  };

  const handleBack = () => {
    if (step === 0) {
      router.push("/projects");
      return;
    }
    setStep((prev) => (Math.max(prev - 1, 0) as WizardStep));
  };

  const handleSubmit = async () => {
    try {
      if (isSubmitting) return;
      const normalized = normalizeDomain(primaryDomain);
      if (!normalized || !isValidDomain(normalized)) {
        toast({ title: "Primary domain required", description: "Provide a valid domain like example.com" });
        return;
      }
      const payload: { name: string; primary_domain: string; industry?: string } = {
        name: projectName.trim(),
        primary_domain: normalized,
        industry,
      };
      const project = await createProject.mutateAsync(payload);
      const projectId = Number(project.id);

      if (competitors.length > 0 && projectId) {
        await Promise.all(
          competitors.map((domain, idx) =>
            projectsApi.addDomain(projectId, {
              domain,
              type: "competitor",
              position: idx,
            })
          )
        );
      }

      toast({ title: "Project created", description: `${project.name} is ready to go.` });
      router.push(`/${project.id}`);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Failed to create project";
      toast({ title: "Creation failed", description: message });
    }
  };

  return (
    <div className="max-w-4xl mx-auto py-8 space-y-6">
      <button
        onClick={() => router.push("/projects")}
        className="inline-flex items-center text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="mr-2 h-4 w-4" /> Back to Projects
      </button>

      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center justify-between">
            <div>
              <div className="text-xs uppercase tracking-wide text-muted-foreground">Project Setup Wizard</div>
              <div className="text-2xl font-semibold mt-1">{stepTitles[step]}</div>
            </div>
            <div className="text-sm text-muted-foreground">Step {step + 1} of {WIZARD_STEPS}</div>
          </CardTitle>
          <CardDescription>{stepDescriptions[step]}</CardDescription>
          <Progress value={progressValue} className="h-2 mt-4" />
        </CardHeader>

        <CardContent className="space-y-8">
          {step === 0 && (
            <div className="grid gap-6 md:grid-cols-2">
              <div className="space-y-3">
                <Label htmlFor="wizard-project-name">Project Name</Label>
                <Input
                  id="wizard-project-name"
                  placeholder="Acme Corp Marketing"
                  value={projectName}
                  onChange={(e) => setProjectName(e.target.value)}
                />
                <p className="text-xs text-muted-foreground">Choose a recognizable name for your team.</p>
              </div>

              <div className="space-y-3">
                <Label>Industry</Label>
                <div className="grid grid-cols-2 gap-2">
                  {industryOptions.map((option) => (
                    <Button
                      key={option.value}
                      type="button"
                      variant={industry === option.value ? "default" : "outline"}
                      className={cn("justify-start", industry === option.value ? "bg-primary text-primary-foreground" : "glass-button")}
                      onClick={() => setIndustry(option.value)}
                    >
                      {option.label}
                    </Button>
                  ))}
                </div>
              </div>
            </div>
          )}

          {step === 1 && (
            <div className="space-y-6">
              <div className="space-y-2">
                <Label htmlFor="wizard-primary-domain">Primary Domain</Label>
                <Input
                  id="wizard-primary-domain"
                  placeholder="example.com"
                  value={primaryDomain}
                  onChange={(e) => setPrimaryDomain(e.target.value)}
                />
                {!canProceedStep1 && primaryDomain && (
                  <Alert variant="destructive" className="mt-2">
                    <AlertTriangle className="h-4 w-4" />
                    <AlertTitle>Invalid domain</AlertTitle>
                    <AlertDescription>Enter a bare domain like example.com (no protocol).</AlertDescription>
                  </Alert>
                )}
              </div>
              <div className="rounded-md border border-dashed p-4 text-sm text-muted-foreground">
                This domain becomes the canonical reference for scans, ranking, and SEO diagnostics. You can manage additional domains later in settings.
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-6">
              <div>
                <Label>Add Competitor Domains (optional)</Label>
                <div className="flex gap-2 mt-2">
                  <Input
                    placeholder="competitor.com"
                    value={newCompetitor}
                    onChange={(e) => setNewCompetitor(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        e.preventDefault();
                        handleAddCompetitor(newCompetitor);
                      }
                    }}
                  />
                  <Button
                    type="button"
                    onClick={() => handleAddCompetitor(newCompetitor)}
                    disabled={competitors.length >= MAX_COMPETITORS}
                  >
                    Add
                  </Button>
                </div>
                <p className="text-xs text-muted-foreground mt-1">Link up to {MAX_COMPETITORS} competitor domains for tracking.</p>
              </div>

              <div className="space-y-3">
                {competitors.length === 0 ? (
                  <div className="rounded-md border p-3 text-sm text-muted-foreground">No competitors added yet.</div>
                ) : (
                  <div className="grid gap-2 sm:grid-cols-2">
                    {competitorBadges}
                  </div>
                )}
              </div>

              <Separator />

              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <Label className="flex items-center gap-2 text-sm font-medium">
                    <Target className="h-4 w-4 text-primary" /> AI Suggestions (sample)
                  </Label>
                </div>
                <div className="grid gap-2 sm:grid-cols-2">
                  {staticSuggestions.map((suggestion) => (
                    <div key={suggestion.domain} className="rounded-md border px-3 py-2 glass-button">
                      <div className="flex items-center justify-between mb-1">
                        <div className="text-sm font-medium">{suggestion.domain}</div>
                        <Badge variant="outline">{Math.round(suggestion.confidence * 100)}% match</Badge>
                      </div>
                      <div className="text-xs text-muted-foreground mb-2">SERP overlap and backlink similarity indicators.</div>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        disabled={competitors.length >= MAX_COMPETITORS}
                        onClick={() => handleAddCompetitor(suggestion.domain)}
                      >
                        Add competitor
                      </Button>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-6">
              <div className="rounded-md border p-4 bg-background/60">
                <div className="flex items-center gap-2 text-lg font-semibold">
                  <CheckCircle2 className="text-primary" /> Review summary
                </div>
                <div className="mt-4 space-y-3 text-sm">
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Project name</span>
                    <span>{projectName}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Industry</span>
                    <span>{industryOptions.find((option) => option.value === industry)?.label ?? industry}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-muted-foreground">Primary domain</span>
                    <span>{normalizeDomain(primaryDomain)}</span>
                  </div>
                  <div>
                    <div className="text-muted-foreground mb-1">Competitors ({competitors.length})</div>
                    <div className="flex flex-wrap gap-2">
                      {competitors.length === 0 ? (
                        <Badge variant="outline">None linked</Badge>
                      ) : (
                        competitors.map((domain) => <Badge key={domain}>{domain}</Badge>)
                      )}
                    </div>
                  </div>
                </div>
              </div>

              <Alert variant="default">
                <Globe className="h-4 w-4" />
                <AlertTitle>Next steps</AlertTitle>
                <AlertDescription>
                  We will create the project, set `{normalizeDomain(primaryDomain)}` as the primary domain, apply industry context, and queue competitor validation. Domain management remains editable from project settings.
                </AlertDescription>
              </Alert>
            </div>
          )}

          <div className="flex items-center justify-between">
            <Button type="button" variant="ghost" onClick={handleBack} disabled={isSubmitting}>
              <ArrowLeft className="mr-2 h-4 w-4" /> {step === 0 ? "Cancel" : "Back"}
            </Button>
            <Button type="button" onClick={handleNext} disabled={isSubmitting}>
              {isFinalStep ? (
                isSubmitting ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" /> Creating...
                  </>
                ) : (
                  "Create project"
                )
              ) : (
                <>
                  Next <ArrowRight className="ml-2 h-4 w-4" />
                </>
              )}
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default ProjectCreateWizardPage;
