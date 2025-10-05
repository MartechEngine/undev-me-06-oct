'use client';

import Link from 'next/link';
import { useMemo, useState } from 'react';
import { useRouter } from 'next/navigation';
import {
  Plus,
  MoreHorizontal,
  Archive,
  Edit2,
  BadgeCheck,
  Clock3,
  AlertTriangle,
  Plug,
} from 'lucide-react';

import { useProjects, useArchiveProject } from '@/hooks/useApi';
import type { Project } from '@/lib/api';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Badge } from '@/components/ui/badge';
import { useToast } from '@/components/ui/use-toast';
import { SkeletonProjectCard } from '@/components/ui/skeleton-library';

type EnhancedProject = Project & {
  dcs_score?: number;
  tracked_keywords?: number;
  critical_issues?: number;
  last_audit?: string;
  validation_state?: string;
  validationState?: string;
  credit_usage?: number;
  creditUsage?: number;
  integrations?: Record<string, unknown> | string[] | null;
  connected_integrations?: string[];
  connectedIntegrations?: string[];
};

const resolveValidationState = (project: EnhancedProject) =>
  project.validation_state ?? project.validationState ?? 'unknown';

const resolveCreditUsage = (project: EnhancedProject) =>
  project.credit_usage ?? project.creditUsage ?? null;

const resolveTrackedKeywords = (project: EnhancedProject) =>
  project.trackedKeywords ?? project.tracked_keywords ?? 0;

const resolveCriticalIssues = (project: EnhancedProject) =>
  project.criticalIssues ?? project.critical_issues ?? 0;

const resolveLastAudit = (project: EnhancedProject) => project.lastAudit ?? project.last_audit ?? '—';

const formatIntegrationLabel = (key: string) =>
  key
    .replace(/[_-]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
    .replace(/\b\w/g, (char) => char.toUpperCase());

const resolveIntegrations = (project: EnhancedProject) => {
  const raw =
    project.integrations ??
    project.connectedIntegrations ??
    project.connected_integrations ??
    (project as unknown as { integration_status?: unknown }).integration_status;

  if (!raw) return [] as string[];

  if (Array.isArray(raw)) {
    return raw.map((value) => String(value)).filter(Boolean);
  }

  if (typeof raw === 'object') {
    return Object.entries(raw)
      .filter(([, value]) => {
        if (!value) return false;
        if (value === true || value === 'connected' || value === 'active') return true;
        if (typeof value === 'object') {
          const status = (value as { status?: string }).status;
          return status ? ['connected', 'active', 'enabled'].includes(status.toLowerCase()) : false;
        }
        return false;
      })
      .map(([key]) => key);
  }

  return [] as string[];
};

const getValidationBadgeProps = (state: string) => {
  const normalized = state.toLowerCase();

  if (['verified', 'complete', 'completed', 'success', 'passed', 'valid'].some((token) => normalized.includes(token))) {
    return {
      icon: BadgeCheck,
      label: 'Verified',
      variant: 'default' as const,
      className: 'bg-emerald-500/10 text-emerald-400 border border-emerald-400/20',
    };
  }

  if (['pending', 'in_progress', 'processing', 'validating', 'queued'].some((token) => normalized.includes(token))) {
    return {
      icon: Clock3,
      label: 'Pending',
      variant: 'secondary' as const,
      className: 'bg-amber-500/10 text-amber-400 border border-amber-400/20',
    };
  }

  if (['failed', 'error', 'invalid', 'expired'].some((token) => normalized.includes(token))) {
    return {
      icon: AlertTriangle,
      label: 'Needs Attention',
      variant: 'destructive' as const,
      className: 'bg-red-500/10 text-red-400 border border-red-500/20',
    };
  }

  return {
    icon: Plug,
    label: 'Unknown',
    variant: 'outline' as const,
    className: 'text-muted-foreground border-dashed',
  };
};

export default function ProjectsPage() {
  const router = useRouter();
  const { toast } = useToast();
  const { data, isLoading, error } = useProjects(false);
  const archiveProject = useArchiveProject();
  const [pendingArchiveId, setPendingArchiveId] = useState<number | null>(null);

  const projects = useMemo(() => (Array.isArray(data) ? (data as EnhancedProject[]) : data ?? []), [data]);
  const isArchiving = archiveProject.isPending;
  const isEmpty = !isLoading && projects.length === 0;

  const handleArchive = async (projectId: number, projectName: string) => {
    try {
      setPendingArchiveId(projectId);
      await archiveProject.mutateAsync(projectId);
      toast({ title: 'Project archived', description: projectName });
    } catch (e: unknown) {
      const message = e instanceof Error ? e.message : 'Failed to archive project';
      toast({ title: 'Error', description: message, variant: 'destructive' });
    } finally {
      setPendingArchiveId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Projects</h1>
          <p className="text-muted-foreground">Manage your workspaces, validation status, and integrations</p>
        </div>
        <Button onClick={() => router.push('/projects/new')}>
          <Plus className="mr-2 h-4 w-4" />
          New Project
        </Button>
      </div>

      {error && (
        <div className="rounded-md bg-destructive/10 text-destructive p-3 text-sm" role="alert">
          Failed to load projects. Please try again.
        </div>
      )}

      {isLoading ? (
        <div
          className="grid gap-6 md:grid-cols-2 lg:grid-cols-3"
          aria-label="Loading projects"
          aria-live="polite"
          aria-busy="true"
        >
          {Array.from({ length: 6 }).map((_, index) => (
            <SkeletonProjectCard key={index} ariaLabel="Loading project" />
          ))}
        </div>
      ) : isEmpty ? (
        <Card className="glass-card p-10 text-center text-muted-foreground">
          <CardHeader>
            <CardTitle>No projects yet</CardTitle>
            <CardDescription>
              Create your first project to track validations, credits, and integrations in one hub.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Button onClick={() => router.push('/projects/new')}>
              <Plus className="mr-2 h-4 w-4" />
              Create Project
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
          {projects.map((project) => {
            const validationState = resolveValidationState(project);
            const validationBadge = getValidationBadgeProps(validationState);
            const creditUsage = resolveCreditUsage(project);
            const trackedKeywords = resolveTrackedKeywords(project);
            const criticalIssues = resolveCriticalIssues(project);
            const lastAudit = resolveLastAudit(project);
            const integrations = resolveIntegrations(project);

            return (
              <Card key={project.id} className="hover:shadow-md transition-shadow glass-card">
                <CardHeader className="flex flex-row items-start justify-between space-y-0 pb-4">
                  <div className="flex-1 space-y-2">
                    <div className="flex items-center gap-2">
                      <CardTitle className="text-base">{project.name}</CardTitle>
                    </div>
                    <CardDescription className="truncate">
                      {project.url || project.primary_domain || project.domain || '—'}
                    </CardDescription>
                    <div className="flex flex-wrap items-center gap-3 text-xs">
                      <span className="text-muted-foreground">Validation</span>
                      <Badge variant={validationBadge.variant} className={validationBadge.className}>
                        <validationBadge.icon className="mr-1 h-3 w-3" />
                        {validationBadge.label}
                      </Badge>
                    </div>
                  </div>
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" className="h-8 w-8 p-0">
                        <MoreHorizontal className="h-4 w-4" />
                        <span className="sr-only">Project actions</span>
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end">
                      <DropdownMenuItem
                        onSelect={(event) => {
                          event.preventDefault();
                          router.push(`/${project.id}/settings`);
                        }}
                      >
                        <Edit2 className="mr-2 h-4 w-4" />
                        Open Settings
                      </DropdownMenuItem>
                      <DropdownMenuItem
                        onSelect={async (event) => {
                          event.preventDefault();
                          if (confirm(`Archive project "${project.name}"?`)) {
                            await handleArchive(Number(project.id), String(project.name));
                          }
                        }}
                        disabled={isArchiving && pendingArchiveId === Number(project.id)}
                      >
                        <Archive className="mr-2 h-4 w-4" />
                        Archive
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="grid grid-cols-2 gap-3 text-sm">
                    <div>
                      <span className="text-muted-foreground">DCS Score</span>
                      <div className="text-lg font-semibold">{typeof project.dcsScore === 'number' ? project.dcsScore : project.dcs_score ?? 0}</div>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Critical issues</span>
                      <div className="flex items-center gap-2 font-medium">
                        {criticalIssues}
                        <Badge variant={criticalIssues > 10 ? 'destructive' : criticalIssues > 5 ? 'secondary' : 'outline'}>
                          {criticalIssues > 0 ? `${criticalIssues} open` : 'Healthy'}
                        </Badge>
                      </div>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Tracked keywords</span>
                      <div className="font-medium">{trackedKeywords.toLocaleString()}</div>
                    </div>
                    <div>
                      <span className="text-muted-foreground">Credits used</span>
                      <div className="font-medium">{creditUsage !== null ? creditUsage : '—'}</div>
                    </div>
                  </div>

                  <div className="space-y-2">
                    <span className="text-xs text-muted-foreground uppercase tracking-wide">Integrations</span>
                    {integrations.length > 0 ? (
                      <div className="flex flex-wrap gap-2">
                        {integrations.map((integration) => (
                          <Badge key={integration} variant="outline" className="glass-button px-2 py-1 text-xs">
                            {formatIntegrationLabel(integration)}
                          </Badge>
                        ))}
                      </div>
                    ) : (
                      <p className="text-xs text-muted-foreground">No integrations linked yet.</p>
                    )}
                  </div>

                  <div className="flex items-center justify-between text-sm text-muted-foreground">
                    <span>Last audited</span>
                    <span>{lastAudit}</span>
                  </div>

                  <div className="flex gap-2 pt-2">
                    <Button variant="outline" size="sm" className="flex-1" asChild>
                      <Link href={`/${project.id}/dashboard`}>
                        View Details
                      </Link>
                    </Button>
                    <Button size="sm" className="flex-1" asChild>
                      <Link href={`/${project.id}/dcs-acs/audit-dashboard`}>
                        New Scan
                      </Link>
                    </Button>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
