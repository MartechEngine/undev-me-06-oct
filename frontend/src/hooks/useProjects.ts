import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { isAxiosError } from 'axios';
import { api } from '@/lib/api';
import { projectsApi, ProjectDomain, ProjectDomainSuggestion, Project as ProjectModel } from '@/lib/api/projects';
import type { User } from '@/lib/api';
import { sanitizeText, isNonEmpty } from '@/lib/validation';
// Local mock flag to avoid importing non-exported symbol from useApi
const USE_MOCK = (process.env.NEXT_PUBLIC_USE_MOCK_APIS || 'false').toLowerCase() === 'true';
import { mockApi } from '@/lib/mockApi';

// Auth hooks
export const useLogin = () => {
  return useMutation({
    mutationFn: ({ email, password }: { email: string; password: string }) => {
      const safeEmail = sanitizeText(email, 256);
      const safePassword = sanitizeText(password, 512);
      if (!isNonEmpty(safeEmail) || !isNonEmpty(safePassword)) {
        throw new Error('Email and password are required');
      }
      return api.auth.login(safeEmail, safePassword);
    },
  });
};

export const useCancelScan = () => {
  return useMutation({
    mutationFn: ({ projectId, scanId }: { projectId: number; scanId: string }) =>
      api.scans.cancel(projectId, scanId),
  });
};

// DCS/ACS additions
export const useACSOverview = (projectId: number) => {
  return useQuery({
    queryKey: ['dcs', 'acs', 'overview', projectId],
    queryFn: () => api.dcs.acsOverview(projectId),
    select: (response: { data: unknown }) => response.data,
    enabled: !!projectId,
  });
};

export const useACSRecommendations = (projectId: number) => {
  return useQuery({
    queryKey: ['dcs', 'acs', 'recommendations', projectId],
    queryFn: () => api.dcs.acsRecommendations(projectId),
    select: (response: { data: unknown }) => response.data,
    enabled: !!projectId,
  });
};

export const useCoreWebVitals = (projectId: number) => {
  return useQuery({
    queryKey: ['dcs', 'performance', 'core-web-vitals', projectId],
    queryFn: () => api.dcs.coreWebVitals(projectId),
    select: (response: { data: unknown }) => response.data,
    enabled: !!projectId,
  });
};

export const useRegister = () => {
  return useMutation({
    mutationFn: ({ email, password, full_name }: { email: string; password: string; full_name?: string }) =>
      api.auth.register(email, password, full_name),
  });
};

// User hooks
export const useUser = () => {
  return useQuery({
    queryKey: ['user', 'me'],
    queryFn: () => api.users.me(),
    select: (response: { data: unknown }) => response.data,
  });
};

export const useUpdateUser = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (userData: Partial<User>) => api.users.updateMe(userData),
    onSuccess: (data) => {
      queryClient.setQueryData(['user', 'me'], data);
    },
  });
};

// Project hooks
export const useProjects = (includeArchived = false) => {
  return useQuery({
    queryKey: ['projects', includeArchived],
    queryFn: () => api.projects.list(includeArchived),
    select: (response: { data: unknown }) => response.data,
  });
};

export const useProject = (projectId: number, options?: { enabled?: boolean }) => {
  return useQuery({
    queryKey: ['projects', projectId, { mock: USE_MOCK }],
    queryFn: async () => {
      // SECURITY: Always check authentication even in mock mode
      if (typeof window !== 'undefined') {
        const token = localStorage.getItem('auth_token');
        if (!token) {
          throw new Error('Authentication required');
        }
      }

      if (USE_MOCK) {
        type MockProjectResponse = { success: boolean; data: unknown; error?: string };
        const res = await mockApi.getProject(String(projectId)) as MockProjectResponse;
        if (res.success === false) {
          throw new Error(res.error || 'Failed to fetch project');
        }
        return { data: res.data };
      }
      return api.projects.get(projectId);
    },
    select: (response: { data: unknown }) => response.data,
    enabled: options?.enabled ?? !!projectId,
  });
};

export const useCreateProject = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: async ({ name, primary_domain, industry: _industry }: { name: string; primary_domain?: string; industry?: string }) => {
      const safeName = sanitizeText(name, 128);
      if (!isNonEmpty(safeName)) throw new Error('Project name is required');
      const sanitizedDomain = primary_domain ? sanitizeText(primary_domain, 512) : undefined;
      if (!sanitizedDomain) {
        throw new Error('Primary domain is required');
      }
      // Backend does not accept `industry` field; omit it from payload.
      const payload: { name: string; primary_domain: string } = { name: safeName, primary_domain: sanitizedDomain };
      try {
        const res = await api.projects.create(payload);
        return (res as { data: ProjectModel }).data;
      } catch (e) {
        if (isAxiosError(e)) {
          const status = e.response?.status;
          const detail = (e.response?.data as { detail?: { code?: string; message?: string; error?: string } } | undefined)?.detail;
          // Backend maps known ValueErrors to detail { code, message }
          const message = (detail && (detail.message || detail.error))
            || (typeof e.response?.data === 'string' ? e.response?.data : null)
            || (status ? `Request failed (${status})` : 'Request failed');
          throw new Error(message);
        }
        throw e as Error;
      }
    },
    onMutate: async (variables) => {
      // Cancel outgoing refetches
      await queryClient.cancelQueries({ queryKey: ['projects'] });

      // Snapshot previous value
      const previousProjects = queryClient.getQueryData(['projects', false]);

      // Create optimistic project
      const optimisticProject: ProjectModel = {
        id: `temp-${Date.now()}`, // Temporary ID
        name: variables.name,
        primary_domain: variables.primary_domain,
        // Add other default fields as needed
      };

      // Optimistically add the project to the list
      queryClient.setQueryData(['projects', false], (old: { data?: unknown[] } | undefined) => {
        if (!old?.data) return old;
        return {
          ...old,
          data: [...old.data, optimisticProject]
        };
      });

      // Return context with snapshot for rollback
      return { previousProjects, optimisticProject };
    },
    onError: (err, variables, context) => {
      // Rollback on error
      if (context?.previousProjects) {
        queryClient.setQueryData(['projects', false], context.previousProjects);
      }
    },
    onSuccess: (project, variables, context) => {
      // Replace the optimistic project with the real one
      queryClient.setQueryData(['projects', false], (old: { data?: unknown[] } | undefined) => {
        if (!old?.data) return old;
        return {
          ...old,
          data: old.data.map((p: unknown) =>
            (typeof p === 'object' && p !== null && 'id' in p && p.id === context?.optimisticProject?.id)
              ? project
              : p
          )
        };
      });

      queryClient.invalidateQueries({ queryKey: ['projects'] });
      if (project?.id) {
        queryClient.setQueryData(['projects', Number(project.id)], { data: project });
      }
    },
  });
};

export const useUpdateProject = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ projectId, name }: { projectId: number; name: string }) => {
      const safeName = sanitizeText(name, 128);
      if (!isNonEmpty(safeName)) throw new Error('Project name is required');
      return api.projects.update(projectId, safeName);
    },
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['projects'] });
      queryClient.setQueryData(['projects', variables.projectId], data);
    },
  });
};

export const useArchiveProject = () => {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (projectId: number) => api.projects.archive(projectId),
    onMutate: async (projectId) => {
      // Cancel outgoing refetches
      await queryClient.cancelQueries({ queryKey: ['projects'] });

      // Snapshot previous value
      const previousProjects = queryClient.getQueryData(['projects', false]);

      // Optimistically remove the project from the list
      queryClient.setQueryData(['projects', false], (old: { data?: unknown[] } | undefined) => {
        if (!old?.data) return old;
        return {
          ...old,
          data: old.data.filter((project: unknown) => {
            return typeof project === 'object' && project !== null && 'id' in project && Number((project as { id: unknown }).id) !== projectId;
          })
        };
      });

      // Return context with snapshot for rollback
      return { previousProjects };
    },
    onError: (err, projectId, context) => {
      // Rollback on error
      if (context?.previousProjects) {
        queryClient.setQueryData(['projects', false], context.previousProjects);
      }
    },
    onSettled: () => {
      // Always refetch after mutation settles
      queryClient.invalidateQueries({ queryKey: ['projects'] });
    },
  });
};

export const useValidateDomain = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ projectId, data }: { projectId: number; data: { primary_domain?: string; method?: 'auto' | 'dns' | 'http' | 'ssl' | 'content' } }) =>
      api.projects.validateDomain(projectId, data),
    onSuccess: (_data, { projectId }) => {
      queryClient.invalidateQueries({ queryKey: ['projects', projectId] });
      queryClient.invalidateQueries({ queryKey: ['projects'] });
    },
  });
};

export const useProjectSettings = (projectId: number) => {
  return useQuery({
    queryKey: ['projects', 'settings', projectId],
    queryFn: () => api.projects.getSettings(projectId),
    select: (response: { data: unknown }) => response.data,
    enabled: !!projectId,
  });
};

export const useUpdateProjectSettings = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ projectId, settings }: { projectId: number; settings: Record<string, unknown> }) =>
      api.projects.updateSettings(projectId, settings),
    onSuccess: (_data, { projectId }) => {
      queryClient.invalidateQueries({ queryKey: ['projects', 'settings', projectId] });
    },
  });
};

export const useDomainValidationLatest = (projectId: number) => {
  return useQuery({
    queryKey: ['projects', 'domain-validation', 'latest', projectId],
    queryFn: async () => {
      try {
        return await api.projects.getDomainValidationLatest(projectId);
      } catch (e) {
        if (isAxiosError(e) && e.response?.status === 404) {
          // No domain validation exists yet – treat as empty state to avoid noisy errors
          return { data: { status: 'none' } } as { data: { status: string } };
        }
        throw e;
      }
    },
    select: (response: { data: { status: string; [k: string]: unknown } }) => response.data,
    enabled: !!projectId,
    retry: false,
  });
};

export const useProjectDomains = (projectId: number) => {
  return useQuery({
    queryKey: ['projects', projectId, 'domains'],
    queryFn: async () => {
      const response = await projectsApi.listDomains(projectId);
      return response.data as ProjectDomain[];
    },
    enabled: !!projectId,
  });
};

export const useAddProjectDomain = (projectId: number) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: { domain: string; type: 'primary' | 'competitor'; position?: number; integrations?: Record<string, unknown> }) =>
      projectsApi.addDomain(projectId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects', projectId, 'domains'] });
      queryClient.invalidateQueries({ queryKey: ['projects', projectId] });
    },
  });
};

export const useUpdateProjectDomain = (projectId: number) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ domainId, payload }: { domainId: number; payload: { promote_to_primary?: boolean; position?: number; integrations?: Record<string, unknown> } }) =>
      projectsApi.updateDomain(projectId, domainId, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects', projectId, 'domains'] });
      queryClient.invalidateQueries({ queryKey: ['projects', projectId] });
    },
  });
};

export const useDeleteProjectDomain = (projectId: number) => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (domainId: number) => projectsApi.deleteDomain(projectId, domainId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['projects', projectId, 'domains'] });
      queryClient.invalidateQueries({ queryKey: ['projects', projectId] });
    },
  });
};

export const useProjectDomainSuggestions = (projectId: number, limit = 4) => {
  return useQuery({
    queryKey: ['projects', projectId, 'domains', 'suggestions', limit],
    queryFn: async () => {
      const response = await projectsApi.suggestDomains(projectId, { limit });
      return response.data as ProjectDomainSuggestion[];
    },
    enabled: !!projectId,
  });
};

// Resolve the project's primary domain for use across the app (scans, toolkits, etc.)
export const usePrimaryDomain = (projectId: number) => {
  const { data: project } = useProject(projectId, { enabled: !!projectId });
  const { data: domains = [] } = useProjectDomains(projectId);
  // Prefer the project's own primary_domain (set at creation) over any domain list entries
  const projectPrimary = (project as unknown as { primary_domain?: string; domain?: string } | undefined)?.primary_domain
    || (project as unknown as { primary_domain?: string; domain?: string } | undefined)?.domain;
  const primaryFromList = domains.find((d) => d.is_primary || d.type === 'primary')?.domain;
  return (projectPrimary || primaryFromList) as string | undefined;
};
