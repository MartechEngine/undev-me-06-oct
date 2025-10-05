'use client';

import React, { createContext, useContext, useEffect, useState } from 'react';
import { mockAuthService, AuthState } from '@/lib/mockAuth';
import { User } from '@/lib/mockData';

interface AuthContextType {
  session: any; // Mock session for compatibility
  user: User | null;
  loading: boolean;
  isAuthenticated: boolean;
  signIn: (email: string, password: string) => Promise<void>;
  signUp: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
  resetPassword: (email: string) => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [session, setSession] = useState<any>(null);
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [isAuthenticated, setIsAuthenticated] = useState(false);

  useEffect(() => {
    // Initialize auth state from localStorage
    mockAuthService.initializeAuth();

    // Subscribe to auth state changes
    const unsubscribe = mockAuthService.subscribe((state: AuthState) => {
      setSession(state.isAuthenticated ? { user: state.user } : null);
      setUser(state.user);
      setIsAuthenticated(state.isAuthenticated);
      setLoading(state.isLoading);
    });

    // Set initial state
    const initialState = mockAuthService.getAuthState();
    setSession(initialState.isAuthenticated ? { user: initialState.user } : null);
    setUser(initialState.user);
    setIsAuthenticated(initialState.isAuthenticated);
    setLoading(initialState.isLoading);

    // Clean up the subscription
    return unsubscribe;
  }, []);

  const signIn = async (email: string, password: string) => {
    try {
      const result = await mockAuthService.login({ email, password });

      if (!result.success) {
        throw new Error(result.error || 'Login failed');
      }
    } catch (error) {
      console.error('Sign in error:', error);
      throw error;
    }
  };

  const signUp = async (email: string, password: string) => {
    try {
      // Mock signup - for demo purposes, just create a session
      const mockUser: User = {
        id: `user-${Date.now()}`,
        email,
        name: email.split('@')[0],
        avatar: `https://api.dicebear.com/7.x/avataaars/svg?seed=${email}`,
        role: 'user',
        createdAt: new Date().toISOString(),
        lastLogin: new Date().toISOString(),
      };

      // Store in localStorage for persistence
      localStorage.setItem('mockAuth', JSON.stringify({
        user: mockUser,
        isAuthenticated: true,
      }));

      setSession({ user: mockUser });
      setUser(mockUser);
      setIsAuthenticated(true);
    } catch (error) {
      console.error('Sign up error:', error);
      throw error;
    }
  };

  const signOut = async () => {
    try {
      await mockAuthService.logout();
      setIsAuthenticated(false);
    } catch (error) {
      console.error('Sign out error:', error);
      throw error;
    }
  };

  const resetPassword = async (email: string) => {
    try {
      const result = await mockAuthService.resetPassword(email);

      if (!result.success) {
        throw new Error(result.error || 'Password reset failed');
      }
    } catch (error) {
      console.error('Password reset error:', error);
      throw error;
    }
  };

  const value = {
    session,
    user,
    loading,
    isAuthenticated,
    signIn,
    signUp,
    signOut,
    resetPassword,
  };

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
