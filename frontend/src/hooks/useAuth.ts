'use client';

import { useState, useEffect, useCallback } from 'react';
import { mockAuthService, type AuthState, type LoginCredentials } from '@/lib/mockAuth';
import { type User } from '@/lib/mockData';
import { api, apiClient } from '@/lib/api';

const USE_MOCK = (process.env.NEXT_PUBLIC_USE_MOCK_APIS || 'true').toLowerCase() === 'true';

type RealAuthState = {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  error: string | null;
};

export function useAuth() {
  const [authState, setAuthState] = useState<AuthState | RealAuthState>({
    user: null,
    isAuthenticated: false,
    isLoading: true,
    error: null,
  });

  // Initialize
  useEffect(() => {
    if (USE_MOCK) {
      // Mock mode: hydrate from mock service
      mockAuthService.initializeAuth();
      const unsubscribe = mockAuthService.subscribe((state) => setAuthState(state));
      setAuthState(mockAuthService.getAuthState());
      return unsubscribe;
    } else {
      // Real mode: validate token via /users/me to avoid stale localStorage
      (async () => {
        try {
          const token = typeof window !== 'undefined' ? localStorage.getItem('auth_token') : null;
          if (!token) {
            setAuthState({ user: null, isAuthenticated: false, isLoading: false, error: null });
            return;
          }
          const me = await api.users.me();
          const user = (me.data as any).data || me.data;
          if (typeof window !== 'undefined') {
            localStorage.setItem('auth_user', JSON.stringify(user));
          }
          setAuthState({ user, isAuthenticated: true, isLoading: false, error: null } as any);
        } catch (e) {
          if (typeof window !== 'undefined') {
            localStorage.removeItem('auth_token');
            localStorage.removeItem('auth_user');
          }
          setAuthState({ user: null, isAuthenticated: false, isLoading: false, error: null } as any);
        }
      })();
      return () => {};
    }
  }, []);

  // Login
  const login = useCallback(async (credentials: LoginCredentials) => {
    if (USE_MOCK) {
      return await mockAuthService.login(credentials);
    }
    setAuthState((s) => ({ ...s, isLoading: true, error: null } as any));
    try {
      const res = await api.auth.login(credentials.email, credentials.password);
      // Expect backend to return { access_token, token_type } or similar
      const data: any = res.data;
      const token: string = data.access_token || data.token || data?.data?.access_token;
      if (!token) throw new Error('No access token in response');

      if (typeof window !== 'undefined') {
        localStorage.setItem('auth_token', token);
      }
      // Set axios default header immediately to avoid race conditions on next page mount
      try {
        apiClient.defaults.headers = apiClient.defaults.headers || {} as any;
        (apiClient.defaults.headers as any).Authorization = `Bearer ${token}`;
      } catch {}

      // Fetch user profile
      const me = await api.users.me();
      const user = (me.data as any).data || me.data;
      if (typeof window !== 'undefined') {
        localStorage.setItem('auth_user', JSON.stringify(user));
      }
      setAuthState({ user, isAuthenticated: true, isLoading: false, error: null } as any);
      return { success: true };
    } catch (err: any) {
      const message = err?.message || 'Login failed';
      setAuthState({ user: null, isAuthenticated: false, isLoading: false, error: message } as any);
      return { success: false, error: message };
    }
  }, []);

  // Logout
  const logout = useCallback(async () => {
    if (USE_MOCK) {
      await mockAuthService.logout();
      return;
    }
    if (typeof window !== 'undefined') {
      localStorage.removeItem('auth_token');
      localStorage.removeItem('auth_user');
    }
    setAuthState({ user: null, isAuthenticated: false, isLoading: false, error: null } as any);
  }, []);

  const resetPassword = useCallback(async (email: string) => {
    if (USE_MOCK) return await mockAuthService.resetPassword(email);
    // Implement real reset when backend is ready
    return { success: false, error: 'Not implemented' };
  }, []);

  const updateProfile = useCallback(async (updates: Partial<User>) => {
    if (USE_MOCK) return await mockAuthService.updateProfile(updates);
    try {
      const res = await api.users.updateMe(updates);
      const user = (res.data as any).data || res.data;
      if (typeof window !== 'undefined') {
        localStorage.setItem('auth_user', JSON.stringify(user));
      }
      setAuthState((s) => ({ ...(s as any), user }));
      return { success: true };
    } catch (e: any) {
      return { success: false, error: e?.message || 'Update failed' };
    }
  }, []);

  return {
    user: (authState as any).user as User | null,
    isAuthenticated: (authState as any).isAuthenticated as boolean,
    isLoading: (authState as any).isLoading as boolean,
    error: (authState as any).error as string | null,
    login,
    logout,
    resetPassword,
    updateProfile,
  };
}

