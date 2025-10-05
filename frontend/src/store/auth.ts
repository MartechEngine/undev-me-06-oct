import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import { api } from '@/lib/api';
import type { User as ApiUser } from '@/lib/api';

// Align with API User shape and allow additional fields from backend when available
export type User = ApiUser & {
  is_verified?: boolean;
  is_super_admin?: boolean;
  created_at?: string;
};

interface AuthState {
  token: string | null;
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
}

interface AuthActions {
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string, full_name?: string) => Promise<void>;
  logout: () => void;
  loadUser: () => Promise<void>;
  updateUser: (userData: Partial<User>) => Promise<void>;
  setToken: (token: string) => void;
  clearAuth: () => void;
}

type AuthStore = AuthState & AuthActions;

export const useAuthStore = create<AuthStore>()(
  persist(
    (set, get) => ({
      // Initial state
      token: null,
      user: null,
      isLoading: false,
      isAuthenticated: false,

      // Actions
      login: async (email: string, password: string) => {
        set({ isLoading: true });
        try {
          const response = await api.auth.login(email, password);
          const { access_token } = response.data;
          
          // Set token
          set({ token: access_token });
          
          // Store token in localStorage for axios interceptor
          if (typeof window !== 'undefined') {
            localStorage.setItem('auth_token', access_token);
          }
          
          // Load user data
          await get().loadUser();
          
          set({ isAuthenticated: true, isLoading: false });
        } catch (error) {
          set({ isLoading: false });
          throw error;
        }
      },

      register: async (email: string, password: string, full_name?: string) => {
        set({ isLoading: true });
        try {
          const response = await api.auth.register(email, password, full_name);
          const user = response.data;
          
          set({ 
            user,
            isLoading: false,
            // Note: Registration doesn't automatically log in
            isAuthenticated: false 
          });
        } catch (error) {
          set({ isLoading: false });
          throw error;
        }
      },

      logout: () => {
        // Clear localStorage
        if (typeof window !== 'undefined') {
          localStorage.removeItem('auth_token');
          localStorage.removeItem('auth_user');
        }
        
        // Clear state
        set({
          token: null,
          user: null,
          isAuthenticated: false,
          isLoading: false,
        });
        
        // Redirect to login
        if (typeof window !== 'undefined') {
          window.location.href = '/login';
        }
      },

      loadUser: async () => {
        const { token } = get();
        if (!token) return;
        
        set({ isLoading: true });
        try {
          const response = await api.users.me();
          const user = response.data;
          
          set({ 
            user,
            isAuthenticated: true,
            isLoading: false 
          });
          
          // Sync to localStorage
          if (typeof window !== 'undefined') {
            localStorage.setItem('auth_user', JSON.stringify(user));
          }
        } catch (error) {
          // If loading user fails, clear auth state
          get().clearAuth();
          set({ isLoading: false });
          throw error;
        }
      },

      updateUser: async (userData: Partial<User>) => {
        set({ isLoading: true });
        try {
          const response = await api.users.updateMe(userData);
          const updatedUser = response.data;
          
          set({ 
            user: updatedUser,
            isLoading: false 
          });
          
          // Sync to localStorage
          if (typeof window !== 'undefined') {
            localStorage.setItem('auth_user', JSON.stringify(updatedUser));
          }
        } catch (error) {
          set({ isLoading: false });
          throw error;
        }
      },

      setToken: (token: string) => {
        set({ token });
        if (typeof window !== 'undefined') {
          localStorage.setItem('auth_token', token);
        }
      },

      clearAuth: () => {
        if (typeof window !== 'undefined') {
          localStorage.removeItem('auth_token');
          localStorage.removeItem('auth_user');
        }
        
        set({
          token: null,
          user: null,
          isAuthenticated: false,
          isLoading: false,
        });
      },
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        token: state.token,
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
      onRehydrateStorage: () => (state) => {
        // After rehydration, sync token to localStorage for axios interceptor
        if (state?.token && typeof window !== 'undefined') {
          localStorage.setItem('auth_token', state.token);
        }
      },
    }
  )
);

// Hook for checking if user is authenticated
export const useAuth = () => {
  const { isAuthenticated, user, isLoading } = useAuthStore();
  return { isAuthenticated, user, isLoading };
};

// Hook for auth actions
export const useAuthActions = () => {
  const { login, register, logout, loadUser, updateUser } = useAuthStore();
  return { login, register, logout, loadUser, updateUser };
};
