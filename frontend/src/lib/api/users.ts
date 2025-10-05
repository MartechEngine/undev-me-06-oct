import { apiClient } from './core';

export interface User {
  id: string | number;
  email: string;
  full_name?: string;
}

export const usersApi = {
  me: () => apiClient.get<User>('/api/v1/users/me'),
  updateMe: (data: Partial<User>) => apiClient.put<User>('/api/v1/users/me', data),
};
