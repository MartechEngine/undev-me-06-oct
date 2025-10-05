import { apiClient } from './core';

export const authApi = {
  login: (email: string, password: string) => {
    const body = new URLSearchParams();
    body.append('username', email);
    body.append('password', password);
    return apiClient.post('/api/v1/auth/login', body, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
  },
  register: (email: string, password: string, full_name?: string) =>
    apiClient.post('/api/v1/auth/register', { email, password, full_name }),
};
