import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { api } from '@/lib/api';
import { withErrorHandling } from '@/lib/errorHandling';
import { sanitizeText, isNonEmpty } from '@/lib/validation';
import type {
  WritingSessionCreate,
  WritingSessionUpdate,
  AIAssistanceRequest,
  ContentScoreRequest,
  TemplateResponse,
  WritingSessionResponse,
} from '@/lib/api';

// AI Writer Studio hooks
export const useCreateWriterSession = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (data: WritingSessionCreate) => {
      const resp = await api.aiWriter.createSession(data);
      return resp.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['writerSessions'] });
    },
  });
};

export const useWriterSessions = (params?: { project_id?: number; content_type?: string; status?: string; limit?: number; offset?: number }) => {
  return useQuery({
    queryKey: ['writerSessions', params],
    queryFn: async () => {
      const resp = await api.aiWriter.listSessions(params);
      return resp.data;
    },
  });
};

export const useWriterSession = (sessionId: string) => {
  return useQuery({
    queryKey: ['writerSession', sessionId],
    queryFn: async () => {
      const resp = await api.aiWriter.getSession(sessionId);
      return resp.data;
    },
    enabled: !!sessionId,
  });
};

export const useUpdateWriterSession = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ sessionId, data }: { sessionId: string; data: WritingSessionUpdate }) => {
      const resp = await api.aiWriter.updateSession(sessionId, data);
      return resp.data;
    },
    onSuccess: (data) => {
      queryClient.setQueryData(['writerSession', data.id], data);
      queryClient.invalidateQueries({ queryKey: ['writerSessions'] });
    },
  });
};

export const useDeleteWriterSession = () => {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (sessionId: string) => {
      await api.aiWriter.deleteSession(sessionId);
      return sessionId;
    },
    onSuccess: (sessionId) => {
      queryClient.removeQueries({ queryKey: ['writerSession', sessionId] });
      queryClient.invalidateQueries({ queryKey: ['writerSessions'] });
    },
  });
};

export const useAIWriterAssist = () => {
  return useMutation({
    mutationFn: async ({ sessionId, request }: { sessionId: string; request: AIAssistanceRequest }) => {
      const resp = await api.aiWriter.getAIAssistance(sessionId, request);
      return resp.data;
    },
  });
};

export const useScoreContent = () => {
  return useMutation({
    mutationFn: async ({ sessionId, request }: { sessionId: string; request: ContentScoreRequest }) => {
      const resp = await api.aiWriter.scoreContent(sessionId, request);
      return resp.data;
    },
  });
};

export const useWriterVersions = (sessionId: string, limit?: number) => {
  return useQuery({
    queryKey: ['writerVersions', sessionId, limit],
    queryFn: async () => {
      const resp = await api.aiWriter.getVersions(sessionId, limit);
      return resp.data;
    },
    enabled: !!sessionId,
  });
};

export const useWriterTemplates = (params?: { content_type?: string; category?: string; public_only?: boolean }) => {
  return useQuery({
    queryKey: ['writerTemplates', params],
    queryFn: async () => {
      const resp = await api.aiWriter.listTemplates(params);
      return resp.data;
    },
  });
};
