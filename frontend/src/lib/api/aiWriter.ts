import { apiClient } from './core';
import type {
  WritingSessionCreate,
  WritingSessionUpdate,
  WritingSessionResponse,
  AIAssistanceRequest,
  AIAssistanceResponse,
  ContentScoreRequest,
  ContentScoreResponse,
  TemplateResponse,
} from '@/lib/api';

export const aiWriterApi = {
  createSession: (data: WritingSessionCreate) =>
    apiClient.post<WritingSessionResponse>('/api/v1/ai-writer/sessions', data),
  listSessions: (params?: { project_id?: number; content_type?: string; status?: string; limit?: number; offset?: number }) =>
    apiClient.get<WritingSessionResponse[]>('/api/v1/ai-writer/sessions', { params }),
  getSession: (sessionId: string) =>
    apiClient.get<WritingSessionResponse>(`/api/v1/ai-writer/sessions/${sessionId}`),
  updateSession: (sessionId: string, data: WritingSessionUpdate) =>
    apiClient.put<WritingSessionResponse>(`/api/v1/ai-writer/sessions/${sessionId}`, data),
  deleteSession: (sessionId: string) =>
    apiClient.delete(`/api/v1/ai-writer/sessions/${sessionId}`),
  getAIAssistance: (sessionId: string, request: AIAssistanceRequest) =>
    apiClient.post<AIAssistanceResponse>(`/api/v1/ai-writer/sessions/${sessionId}/ai-assist`, request),
  scoreContent: (sessionId: string, request: ContentScoreRequest) =>
    apiClient.post<ContentScoreResponse>(`/api/v1/ai-writer/sessions/${sessionId}/score`, request),
  getVersions: (sessionId: string, limit?: number) =>
    apiClient.get(`/api/v1/ai-writer/sessions/${sessionId}/versions`, { params: { limit } }),
  listTemplates: (params?: { content_type?: string; category?: string; public_only?: boolean }) =>
    apiClient.get<TemplateResponse[]>('/api/v1/ai-writer/templates', { params }),
};
