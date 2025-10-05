import React, { useMemo, useState } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Progress } from "@/components/ui/progress";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { useParams } from "next/navigation";
import { useToast } from "@/components/ui/use-toast";
import {
  useProjectSettings,
  useUpdateProjectSettings,
  useValidateDomain,
  useDomainValidationLatest,
  useProject,
  useUpdateProject,
} from "@/hooks/useApi";
import {
  useProjectDomains,
  useAddProjectDomain,
  useUpdateProjectDomain,
  useDeleteProjectDomain,
  useProjectDomainSuggestions,
} from "@/hooks/useProjects";
import {
  Building2,
  Target,
  Globe,
  Sparkles,
  Plus,
  AlertTriangle,
  Archive,
  Trash2,
  Info,
  ArrowUpRight,
} from "lucide-react";

const ProjectSettings = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const { toast } = useToast();
  const [projectData, setProjectData] = useState({
    name: "",
    domain: "",
    industry: "Digital Marketing",
  });
  // Backend settings (thin wiring)
  const projectIdNumber = Number(projectId || 0);
  const settings = useProjectSettings(projectIdNumber);
  const updateSettings = useUpdateProjectSettings();
  const validateDomain = useValidateDomain();
  const domainValidation = useDomainValidationLatest(projectIdNumber);
  const { data: project } = useProject(projectIdNumber, { enabled: !!projectIdNumber });
  const updateProject = useUpdateProject();
  const {
    data: domainsData = [],
    isLoading: domainsLoading,
  } = useProjectDomains(projectIdNumber);
  const addDomain = useAddProjectDomain(projectIdNumber);
  const updateDomain = useUpdateProjectDomain(projectIdNumber);
  const deleteDomain = useDeleteProjectDomain(projectIdNumber);
  const {
    data: domainSuggestions = [],
    isLoading: suggestionsLoading,
  } = useProjectDomainSuggestions(projectIdNumber, 6);

  const [newCompetitor, setNewCompetitor] = useState("");
  const [pendingPromotionId, setPendingPromotionId] = useState<number | null>(null);
  const [pendingDeleteId, setPendingDeleteId] = useState<number | null>(null);

  // Initialize local state from project when it loads
  React.useEffect(() => {
    if (project) {
      setProjectData((prev) => ({
        ...prev,
        name: project.name || prev.name,
      }));
    }
  }, [project]);

  const primaryDomain = useMemo(() => {
    return domainsData.find((domain) => domain.type === "primary" || domain.is_primary);
  }, [domainsData]);

  React.useEffect(() => {
    if (primaryDomain?.domain) {
      setProjectData((prev) => ({ ...prev, domain: primaryDomain.domain }));
    } else if (project?.primary_domain || project?.domain) {
      setProjectData((prev) => ({
        ...prev,
        domain: project.primary_domain || project.domain || prev.domain,
      }));
    }
  }, [primaryDomain, project]);

  const competitorDomains = useMemo(() => {
    return domainsData.filter((domain) => domain.type === "competitor");
  }, [domainsData]);

  const [projectCount] = useState(3);
  const maxProjects = 10;

  // Prefill industry from backend settings
  React.useEffect(() => {
    const s = (settings.data as { project_id?: number; settings?: Record<string, unknown> } | undefined)?.settings || {};
    const uiIndustry = (s as { ui_industry?: string }).ui_industry;
    if (uiIndustry) setProjectData((p) => ({ ...p, industry: uiIndustry }));
  }, [settings.data]);

  const normalizeDomain = (value: string) => {
    const trimmed = value.trim().toLowerCase();
    return trimmed.replace(/^https?:\/\//, "");
  };

  const isValidDomain = (value: string) => {
    const normalized = normalizeDomain(value);
    if (!normalized) {
      return false;
    }
    return /^[a-z0-9.-]+\.[a-z]{2,}$/i.test(normalized);
  };

  const handleAddCompetitor = async (domain: string) => {
    if (!projectIdNumber || addDomain.isPending) return;
    const normalized = normalizeDomain(domain);
    if (!isValidDomain(normalized)) {
      toast({ title: "Invalid domain", description: "Enter a domain like competitor.com" });
      return;
    }
    if (competitorDomains.some((item) => item.domain === normalized)) {
      toast({ title: "Duplicate domain", description: `${normalized} is already tracked.` });
      return;
    }
    if (competitorDomains.length >= 4) {
      toast({ title: "Limit reached", description: "You can link up to 4 competitor domains." });
      return;
    }
    try {
      await addDomain.mutateAsync({
        domain: normalized,
        type: "competitor",
        position: competitorDomains.length,
      });
      setNewCompetitor("");
      toast({ title: "Competitor added", description: `${normalized} will be validated shortly.` });
    } catch (error) {
      const resp = (error as { response?: { data?: { detail?: { code?: string; message?: string } } } }).response?.data?.detail;
      const msg = resp?.message || (error instanceof Error ? error.message : "Failed to add competitor domain");
      toast({ title: "Error", description: msg });
    }
  };

  const handleRemoveCompetitor = async (domainId: number) => {
    setPendingDeleteId(domainId);
    try {
      await deleteDomain.mutateAsync(domainId);
      toast({ title: "Removed", description: "Competitor domain removed." });
    } catch (error) {
      const resp = (error as { response?: { data?: { detail?: { code?: string; message?: string } } } }).response?.data?.detail;
      const msg = resp?.message || (error instanceof Error ? error.message : "Failed to remove domain");
      toast({ title: "Error", description: msg });
    } finally {
      setPendingDeleteId((current) => (current === domainId ? null : current));
    }
  };

  const handlePromoteCompetitor = async (domainId: number) => {
    setPendingPromotionId(domainId);
    try {
      await updateDomain.mutateAsync({ domainId, payload: { promote_to_primary: true } });
      toast({ title: "Primary updated", description: "Domain promoted to primary." });
    } catch (error) {
      const resp = (error as { response?: { data?: { detail?: { code?: string; message?: string } } } }).response?.data?.detail;
      const msg = resp?.message || (error instanceof Error ? error.message : "Failed to promote domain");
      toast({ title: "Error", description: msg });
    } finally {
      setPendingPromotionId((current) => (current === domainId ? null : current));
    }
  };

  // Scroll to domain management if arriving with a hash
  React.useEffect(() => {
    if (typeof window === 'undefined') return;
    const hash = window.location.hash?.toLowerCase();
    if (hash === '#domains' || hash === '#domain-management') {
      const el = document.getElementById('domain-management');
      if (el) {
        el.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }
    }
  }, []);

  return (
    <div className="space-y-6">
      {/* Project Limits */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Building2 size={18} className="text-primary" />
            Project Limits
          </CardTitle>
          <CardDescription>
            Monitor your active project usage and limits
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span>Active Projects</span>
              <span className="text-muted-foreground">{projectCount} / {maxProjects}</span>
            </div>
            <Progress value={(projectCount / maxProjects) * 100} className="h-2" />
          </div>
          
          <Alert className="glass-card border-amber-500/50">
            <Info className="h-4 w-4 text-amber-500" />
            <AlertDescription className="text-amber-200">
              You have {maxProjects - projectCount} project slots remaining. 
              Archive or delete projects to free up space for new ones.
            </AlertDescription>
          </Alert>
        </CardContent>
      </Card>

      {/* Project Configuration */}
      <Card className="glass-card">
        <CardHeader>
          <CardTitle>Project Information</CardTitle>
          <CardDescription>
            Basic details about your project and primary domain
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          {/* Thin wiring controls */}
          <div className="flex flex-wrap items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={!projectId || settings.isFetching}
              onClick={() => settings.refetch()}
            >
              Load Backend Settings
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={!projectId || updateProject.isPending || !projectData.name}
              onClick={async () => {
                try {
                  await updateProject.mutateAsync({ projectId: Number(projectId), name: projectData.name.trim() });
                  toast({ title: "Saved", description: "Project name updated." });
                } catch (e) {
                  const msg = e instanceof Error ? e.message : "Failed to update project name";
                  toast({ title: "Error", description: msg });
                }
              }}
            >
              Save Project Name
            </Button>
            <Button
              variant="outline"
              size="sm"
              disabled={!projectId || updateSettings.isPending}
              onClick={async () => {
                try {
                  await updateSettings.mutateAsync({
                    projectId: Number(projectId),
                    settings: {
                      ui_industry: projectData.industry,
                    },
                  });
                  toast({ title: "Saved", description: "Project settings updated." });
                } catch (e) {
                  const msg = e instanceof Error ? e.message : "Failed to update settings";
                  toast({ title: "Error", description: msg });
                }
              }}
            >
              Save Settings (Backend)
            </Button>
            <Button
              size="sm"
              disabled={!projectId || validateDomain.isPending}
              onClick={async () => {
                try {
                  const primary = projectData.domain || project?.primary_domain || project?.domain || "";
                  await validateDomain.mutateAsync({ projectId: Number(projectId), data: { primary_domain: primary, method: 'auto' } });
                  await domainValidation.refetch();
                  toast({ title: "Domain Validation", description: `Queued validation for ${primary}` });
                } catch (e) {
                  const msg = e instanceof Error ? e.message : "Failed to validate domain";
                  toast({ title: "Error", description: msg });
                }
              }}
            >
              Validate Domain
            </Button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="space-y-2">
              <Label htmlFor="project-name">Project Name</Label>
              <Input
                id="project-name"
                value={projectData.name}
                onChange={(e) => setProjectData({ ...projectData, name: e.target.value })}
                className="glass-button"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="primary-domain">Primary Domain</Label>
              <Input
                id="primary-domain"
                value={primaryDomain?.domain || projectData.domain}
                readOnly
                disabled
                className="glass-button opacity-90"
              />
              <div className="text-[11px] text-muted-foreground">
                Manage primary/competitor domains below. Promote a competitor to switch the primary.
              </div>
            </div>
          </div>

          {/* Domain Validation Status */}
          <div className="rounded-lg border p-3 bg-background/40">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-sm font-medium">Domain Validation</div>
                <div className="text-xs text-muted-foreground">
                  {domainValidation.isLoading ? 'Checking status…' : `Status: ${domainValidation.data?.status ?? 'unknown'}`}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <Badge variant="outline">{primaryDomain?.domain || projectData.domain || project?.primary_domain || project?.domain || "—"}</Badge>
                <Button
                  size="sm"
                  variant="outline"
                  disabled={validateDomain.isPending || !projectId}
                  onClick={async () => {
                    try {
                      const primary = projectData.domain || project?.primary_domain || project?.domain || "";
                      await validateDomain.mutateAsync({ projectId: Number(projectId), data: { primary_domain: primary, method: 'auto' } });
                      await domainValidation.refetch();
                      toast({ title: 'Validation started', description: `Queued for ${primary}` });
                    } catch (e) {
                      const msg = e instanceof Error ? e.message : 'Failed to start validation';
                      toast({ title: 'Error', description: msg });
                    }
                  }}
                >
                  Re-Validate
                </Button>
              </div>
            </div>
            {Boolean(domainValidation.data?.checked_at) && (
              <div className="text-[11px] text-muted-foreground mt-1">
                {(() => {
                  const ts = domainValidation.data?.checked_at as unknown as string | undefined;
                  return ts ? `Last checked: ${new Date(ts).toLocaleString()}` : null;
                })()}
              </div>
            )}
          </div>
          
          <div className="space-y-2">
            <Label htmlFor="industry">Industry</Label>
            <Select value={projectData.industry} onValueChange={(value) => setProjectData({ ...projectData, industry: value })}>
              <SelectTrigger className="glass-button">
                <SelectValue placeholder="Select your industry" />
              </SelectTrigger>
              <SelectContent className="glass-card">
                <SelectItem value="Digital Marketing">Digital Marketing</SelectItem>
                <SelectItem value="E-commerce">E-commerce</SelectItem>
                <SelectItem value="SaaS">SaaS</SelectItem>
                <SelectItem value="Healthcare">Healthcare</SelectItem>
                <SelectItem value="Finance">Finance</SelectItem>
                <SelectItem value="Real Estate">Real Estate</SelectItem>
                <SelectItem value="Education">Education</SelectItem>
                <SelectItem value="Other">Other</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="flex gap-3 pt-4">
            <Button className="btn-primary">Save Changes</Button>
            <Button variant="ghost" className="btn-ghost">Cancel</Button>
          </div>

          {/* Note about domain linkage */}
          <div className="pt-1 text-[11px] text-muted-foreground">
            One primary domain + up to 4 competitor domains can be linked to a project.
          </div>
        </CardContent>
      </Card>

      {/* Domain Management */}
      <div id="domain-management" className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="glass-card">
          <CardHeader>
            <CardTitle className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Target size={18} className="text-primary" />
                Competitor Domains
              </div>
              <Badge variant="outline" className="glass-button">
                {competitorDomains.length} / 4
              </Badge>
            </CardTitle>
            <CardDescription>
              Link competitor domains to power SERP and backlink comparisons
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {domainsLoading ? (
                <div className="text-xs text-muted-foreground">Loading domains…</div>
              ) : competitorDomains.length === 0 ? (
                <div className="text-xs text-muted-foreground">No competitor domains linked. Add one below.</div>
              ) : (
                competitorDomains.map((domain) => (
                  <div key={domain.id} className="flex items-center justify-between rounded-lg border border-white/10 p-3">
                    <div className="space-y-1">
                      <div className="text-sm font-medium flex items-center gap-2">
                        <Globe size={14} className="text-primary" />
                        {domain.domain}
                      </div>
                      <div className="text-xs text-muted-foreground">Linked since {new Date(domain.created_at).toLocaleDateString()}</div>
                    </div>
                    <div className="flex gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={
                          addDomain.isPending ||
                          updateDomain.isPending ||
                          pendingPromotionId === domain.id
                        }
                        onClick={() => handlePromoteCompetitor(domain.id)}
                      >
                        <ArrowUpRight size={14} className="mr-1" />
                        Promote
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        disabled={
                          addDomain.isPending ||
                          deleteDomain.isPending ||
                          pendingDeleteId === domain.id
                        }
                        onClick={() => handleRemoveCompetitor(domain.id)}
                      >
                        <Trash2 size={14} />
                      </Button>
                    </div>
                  </div>
                ))
              )}
            </div>
            <div className="mt-4 flex items-center gap-2">
              <Input
                placeholder="competitor.com"
                className="flex-1"
                value={newCompetitor}
                onChange={(event) => setNewCompetitor(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") {
                    event.preventDefault();
                    handleAddCompetitor(newCompetitor);
                  }
                }}
              />
              <Button
                onClick={() => handleAddCompetitor(newCompetitor)}
                disabled={competitorDomains.length >= 4 || addDomain.isPending}
              >
                Add
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card className="glass-card">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Sparkles size={18} className="text-primary" />
              Suggested Competitors
            </CardTitle>
            <CardDescription>
              Based on SERP overlap, backlink patterns, and shared keywords
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {suggestionsLoading ? (
                <div className="text-xs text-muted-foreground">Curating suggestions…</div>
              ) : domainSuggestions.length === 0 ? (
                <div className="text-xs text-muted-foreground">Suggestions will appear after initial scans and data ingestion.</div>
              ) : (
                domainSuggestions.map((suggestion) => (
                  <div key={suggestion.domain} className="p-3 rounded-lg glass-button">
                    <div className="flex items-center justify-between mb-2">
                      <div className="font-medium text-sm">{suggestion.domain}</div>
                      <div className="flex items-center gap-2">
                        <Badge variant="outline">{Math.round((suggestion.confidence ?? 0) * 100)}% match</Badge>
                        <Button
                          size="sm"
                          onClick={() => handleAddCompetitor(suggestion.domain)}
                          className="btn-primary h-6 px-2 text-xs"
                          disabled={competitorDomains.length >= 4 || addDomain.isPending}
                        >
                          <Plus size={12} className="mr-1" />
                          Add
                        </Button>
                      </div>
                    </div>
                    <div className="text-xs text-muted-foreground">High overlap across keywords and backlinks.</div>
                  </div>
                ))
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Danger Zone */}
      <Card className="glass-card border-destructive/50">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-destructive">
            <AlertTriangle size={18} />
            Project Actions
          </CardTitle>
          <CardDescription>
            Manage project lifecycle and data
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center justify-between p-4 rounded-lg bg-amber-500/10 border border-amber-500/30">
            <div>
              <h4 className="font-semibold text-amber-300">Archive Project</h4>
              <p className="text-sm text-muted-foreground">
                Hide this project from your dashboard. You can restore it later.
              </p>
            </div>
            <Button variant="outline" className="border-amber-500/50 text-amber-300 hover:bg-amber-500/10">
              <Archive size={14} className="mr-1" />
              Archive
            </Button>
          </div>

          <div className="flex items-center justify-between p-4 rounded-lg bg-destructive/10 border border-destructive/30">
            <div>
              <h4 className="font-semibold text-destructive">Delete Project</h4>
              <p className="text-sm text-muted-foreground">
                Permanently delete this project and all associated data.
              </p>
            </div>
            <Button variant="destructive" className="bg-destructive/90 hover:bg-destructive">
              <Trash2 size={14} className="mr-1" />
              Delete
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

export default ProjectSettings;