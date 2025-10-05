"use client";

import React, { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { Plus, Search, Grid3X3, List, Settings, Globe, Archive } from "lucide-react";

import { useProjects, useArchiveProject } from "@/hooks/useApi";
import type { Project } from "@/lib/api";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { SkeletonProjectCard, SkeletonTable } from "@/components/ui/skeleton-library";

type EnhancedProject = Project & {
  dcsScore?: number;
  dcs_score?: number;
  trackedKeywords?: number;
  tracked_keywords?: number;
  criticalIssues?: number;
  critical_issues?: number;
  lastAudit?: string;
  last_audit?: string;
  validation_state?: string;
  validationState?: string;
  creditUsage?: number;
  credit_usage?: number;
};

const resolveArray = (data: unknown): EnhancedProject[] => {
  if (!data) return [];
  if (Array.isArray(data)) return data as EnhancedProject[];
  if (typeof data === "object" && data) {
    const maybeItems = (data as { items?: EnhancedProject[] }).items;
    if (Array.isArray(maybeItems)) return maybeItems;
    const maybeData = (data as { data?: EnhancedProject[] }).data;
    if (Array.isArray(maybeData)) return maybeData;
  }
  return [];
};

const resolveValidationState = (project: EnhancedProject) =>
  project.validation_state ?? project.validationState ?? "unknown";

const resolveDcsScore = (project: EnhancedProject) => project.dcsScore ?? project.dcs_score ?? 0;

const resolveTrackedKeywords = (project: EnhancedProject) =>
  project.trackedKeywords ?? project.tracked_keywords ?? 0;

const resolveCriticalIssues = (project: EnhancedProject) =>
  project.criticalIssues ?? project.critical_issues ?? 0;

const resolveLastAudit = (project: EnhancedProject) => project.lastAudit ?? project.last_audit ?? "—";

const resolveCreditUsage = (project: EnhancedProject) => project.creditUsage ?? project.credit_usage ?? undefined;

const getDcsScoreColor = (score: number) => {
  if (score >= 90) return "text-emerald-400";
  if (score >= 70) return "text-yellow-400";
  if (score >= 50) return "text-orange-400";
  return "text-red-400";
};

const getIssuesBadgeVariant = (issues: number) => {
  if (issues > 10) return "destructive";
  if (issues > 5) return "secondary";
  return "outline";
};

export default function ProjectsPage() {
  const router = useRouter();
  const [viewMode, setViewMode] = useState<"card" | "table">("card");
  const [search, setSearch] = useState("");
  const [pendingArchiveId, setPendingArchiveId] = useState<number | null>(null);

  const { data, isLoading, isError } = useProjects(false);
  const { mutate: archiveProject, isPending: isArchiving } = useArchiveProject();

  const projects = useMemo(() => resolveArray(data), [data]);

  const filteredProjects = useMemo(() => {
    const query = search.trim().toLowerCase();
    if (!query) return projects;
    return projects.filter((project) => {
      const name = project.name?.toLowerCase() ?? "";
      const domain = project.primary_domain?.toLowerCase() ?? project.domain?.toLowerCase() ?? "";
      return name.includes(query) || domain.includes(query);
    });
  }, [projects, search]);

  const wizardHref = "/projects/new";

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="glass-card p-6 rounded-xl">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold mb-2">My Projects</h1>
            <p className="text-muted-foreground">Manage your SEO projects and track their performance</p>
          </div>
          <Button className="bg-primary hover:bg-primary/90" onClick={() => router.push(wizardHref)}>
            <Plus size={16} className="mr-2" />
            Create New Project
          </Button>
        </div>

        <div className="flex flex-col sm:flex-row gap-4 mt-6">
          <div className="relative flex-1">
            <Search
              size={16}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground"
            />
            <Input
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Search projects..."
              className="pl-10 glass-button"
              aria-label="Search projects"
            />
          </div>
          <div className="flex gap-2" role="group" aria-label="View mode selection">
            <Button
              variant={viewMode === "card" ? "default" : "outline"}
              size="sm"
              onClick={() => setViewMode("card")}
              className={viewMode === "card" ? "bg-primary" : "glass-button"}
              aria-pressed={viewMode === "card"}
              aria-label="Card view"
            >
              <Grid3X3 size={16} className="mr-2" />
              Card View
            </Button>
            <Button
              variant={viewMode === "table" ? "default" : "outline"}
              size="sm"
              onClick={() => setViewMode("table")}
              className={viewMode === "table" ? "bg-primary" : "glass-button"}
              aria-pressed={viewMode === "table"}
              aria-label="Table view"
            >
              <List size={16} className="mr-2" />
              Table View
            </Button>
          </div>
        </div>
      </div>

      {isLoading ? (
        viewMode === "card" ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6" aria-label="Loading projects" aria-busy="true">
            {Array.from({ length: 6 }).map((_, i) => (
              <SkeletonProjectCard key={i} ariaLabel="Loading project" />
            ))}
          </div>
        ) : (
          <Card className="glass-card p-6" aria-label="Loading project table" aria-busy="true">
            <SkeletonTable rows={6} columns={5} />
          </Card>
        )
      ) : isError ? (
        <div className="text-center py-12 text-red-400">Failed to load projects</div>
      ) : filteredProjects.length === 0 ? (
        <div className="glass-card p-10 rounded-xl text-center text-muted-foreground">
          <h2 className="text-xl font-semibold mb-2">No projects found</h2>
          <p className="text-sm mb-4">
            {search
              ? "Try adjusting your search query or create a new project to get started."
              : "Create your first project to start tracking SEO performance."}
          </p>
          <Button onClick={() => router.push(wizardHref)} className="bg-primary hover:bg-primary/90">
            <Plus size={16} className="mr-2" />
            Create Project
          </Button>
        </div>
      ) : viewMode === "card" ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredProjects.map((project) => {
            const dcsScore = resolveDcsScore(project);
            const trackedKeywords = resolveTrackedKeywords(project);
            const criticalIssues = resolveCriticalIssues(project);
            const lastAudit = resolveLastAudit(project);
            const creditUsage = resolveCreditUsage(project);
            const validationState = resolveValidationState(project);

            return (
              <Card
                key={project.id}
                className="glass-card p-6 hover:bg-white/5 transition-colors cursor-pointer"
                onClick={() => router.push(`/${project.id}/dashboard`)}
              >
                <div className="space-y-4">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="font-semibold text-lg">{project.name}</h3>
                      <div className="flex items-center gap-1 text-sm text-muted-foreground">
                        <Globe size={14} />
                        <span>{project.url || project.primary_domain || project.domain || ""}</span>
                      </div>
                      <div className="text-xs text-muted-foreground mt-1">
                        Validation: {validationState}
                      </div>
                    </div>
                    <div className="flex gap-1">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="glass-button"
                        onClick={(e) => {
                          e.stopPropagation();
                          router.push(`/${project.id}/settings`);
                        }}
                        aria-label={`Project settings for ${project.name}`}
                      >
                        <Settings size={14} />
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        className="glass-button text-red-400 hover:text-red-300"
                        disabled={isArchiving || pendingArchiveId === project.id}
                        onClick={(e) => {
                          e.stopPropagation();
                          if (confirm(`Archive project "${project.name}"?`)) {
                            setPendingArchiveId(project.id as number);
                            archiveProject(project.id as number, {
                              onSettled: () => setPendingArchiveId(null),
                            });
                          }
                        }}
                        aria-label={`Archive project ${project.name}`}
                      >
                        <Archive size={14} />
                      </Button>
                    </div>
                  </div>

                  <div className="flex items-center justify-center py-4">
                    <div className="text-center">
                      <div className={`text-3xl font-bold ${getDcsScoreColor(dcsScore)}`}>
                        {dcsScore}
                      </div>
                      <div className="text-sm text-muted-foreground">DCS Score</div>
                    </div>
                  </div>

                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Last audited:</span>
                      <span>{lastAudit}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Tracked keywords:</span>
                      <span>{trackedKeywords.toLocaleString()}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Credits used:</span>
                      <span>{creditUsage ?? "—"}</span>
                    </div>
                    <div className="flex justify-between items-center">
                      <span className="text-muted-foreground">Critical issues:</span>
                      <Badge variant={getIssuesBadgeVariant(criticalIssues)}>
                        {criticalIssues} issues
                      </Badge>
                    </div>
                  </div>

                  <div className="flex gap-2">
                    <Button
                      className="flex-1 bg-primary hover:bg-primary/90"
                      onClick={(e) => {
                        e.stopPropagation();
                        router.push(`/${project.id}/dashboard`);
                      }}
                    >
                      <Settings size={16} className="mr-2" />
                      Manage Project
                    </Button>
                    <Button
                      variant="outline"
                      className="glass-button"
                      onClick={(e) => {
                        e.stopPropagation();
                        router.push(`/${project.id}/dcs-acs/audit-dashboard`);
                      }}
                      aria-label={`Start a new scan for project ${project.name}`}
                    >
                      Start Scan
                    </Button>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      ) : (
        <Card className="glass-card p-6">
          {isLoading ? (
            <SkeletonTable rows={6} columns={5} />
          ) : (
            <table className="w-full text-left">
              <thead>
                <tr>
                  <th className="p-3">Project Name</th>
                  <th className="p-3">Domain</th>
                  <th className="p-3">DCS Score</th>
                  <th className="p-3">Critical Issues</th>
                  <th className="p-3">Tracked Keywords</th>
                  <th className="p-3">Last Audited</th>
                  <th className="p-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {filteredProjects.map((project) => {
                  const dcsScore = resolveDcsScore(project);
                  const trackedKeywords = resolveTrackedKeywords(project);
                  const criticalIssues = resolveCriticalIssues(project);
                  const lastAudit = resolveLastAudit(project);
                  const validationState = resolveValidationState(project);

                  return (
                    <tr key={project.id} className="border-b border-white/5 hover:bg-white/5">
                      <td className="p-3">
                        <button
                          type="button"
                          className="font-medium text-left hover:underline"
                          onClick={() => router.push(`/${project.id}/dashboard`)}
                        >
                          {project.name}
                        </button>
                      </td>
                      <td className="p-3">
                        <div className="flex items-center gap-1">
                          <Globe size={14} className="text-muted-foreground" />
                          <span>{project.primary_domain || project.domain}</span>
                        </div>
                        <div className="text-xs text-muted-foreground">Validation: {validationState}</div>
                      </td>
                      <td className="p-3">
                        <span className={`font-bold ${getDcsScoreColor(dcsScore)}`}>{dcsScore}</span>
                      </td>
                      <td className="p-3">
                        <Badge variant={getIssuesBadgeVariant(criticalIssues)}>{criticalIssues}</Badge>
                      </td>
                      <td className="p-3">
                        <span>{trackedKeywords.toLocaleString()}</span>
                      </td>
                      <td className="p-3">
                        <span className="text-muted-foreground">{lastAudit}</span>
                      </td>
                      <td className="p-3">
                        <div className="flex gap-2">
                          <Button
                            variant="outline"
                            size="sm"
                            className="glass-button"
                            onClick={() => router.push(`/${project.id}/dashboard`)}
                            aria-label={`Manage project ${project.name}`}
                          >
                            <Settings size={14} className="mr-1" />
                            Manage
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            className="glass-button"
                            onClick={() => router.push(`/${project.id}/settings`)}
                            aria-label={`Settings for ${project.name}`}
                          >
                            Settings
                          </Button>
                          <Button
                            variant="outline"
                            size="sm"
                            className="glass-button text-red-400 hover:text-red-300"
                            disabled={isArchiving || pendingArchiveId === project.id}
                            onClick={() => {
                              if (confirm(`Archive project "${project.name}"?`)) {
                                setPendingArchiveId(project.id as number);
                                archiveProject(project.id as number, {
                                  onSettled: () => setPendingArchiveId(null),
                                });
                              }
                            }}
                            aria-label={`Archive project ${project.name}`}
                          >
                            <Archive size={14} />
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </Card>
      )}
      </div>
    );
  }
