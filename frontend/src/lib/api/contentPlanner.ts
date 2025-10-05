import { apiClient } from './core';

export const contentPlannerApi = {
  // Plan Items
  listPlanItems: (params?: { project_id?: number; status?: string; content_type?: string; start_date?: string; end_date?: string; limit?: number; offset?: number }) =>
    apiClient.get('/api/v1/content-planner/plan-items', { params }),
  createPlanItem: (data: { title: string; content_type: string; project_id?: number; description?: string; scheduled_date?: string; due_date?: string; target_audience?: string; keywords?: string[]; channels?: string[]; priority?: string; estimated_hours?: number; assigned_to?: number }) =>
    apiClient.post('/api/v1/content-planner/plan-items', data),
  getPlanItem: (itemId: string) =>
    apiClient.get(`/api/v1/content-planner/plan-items/${itemId}`),
  updatePlanItem: (itemId: string, data: Partial<{ title: string; description: string; status: string; scheduled_date: string; due_date: string; published_date: string; target_audience: string; keywords: string[]; channels: string[]; priority: string; estimated_hours: number; actual_hours: number; assigned_to: number; writer_session_id: string; social_campaign_id: string }>) =>
    apiClient.put(`/api/v1/content-planner/plan-items/${itemId}`, data),
  deletePlanItem: (itemId: string) =>
    apiClient.delete(`/api/v1/content-planner/plan-items/${itemId}`),

  // Calendar
  getCalendarView: (params?: { project_id?: number; start_date?: string; end_date?: string }) =>
    apiClient.get('/api/v1/content-planner/calendar', { params }),
  createCalendar: (data: { name: string; project_id?: number; description?: string; color?: string; default_channels?: string[]; default_tags?: string[] }) =>
    apiClient.post('/api/v1/content-planner/calendars', data),
  listCalendars: (params?: { project_id?: number }) =>
    apiClient.get('/api/v1/content-planner/calendars', { params }),
};
