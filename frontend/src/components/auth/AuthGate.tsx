'use client';

import React, { useEffect } from 'react';
import { useRouter, usePathname } from 'next/navigation';
import { useAuth } from '@/hooks/useAuth';

interface AuthGateProps {
  children: React.ReactNode;
}

export default function AuthGate({ children }: AuthGateProps) {
  const { isAuthenticated, isLoading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    // Never redirect while loading
    if (isLoading) return;

    // Allow auth routes
    const isAuthRoute = pathname?.startsWith('/login') || pathname?.startsWith('/register');

    // If a token exists, allow the page to proceed; API layer will 401 if invalid and handle redirect
    const hasToken = typeof window !== 'undefined' && !!localStorage.getItem('auth_token');

    if (!isAuthRoute && !isAuthenticated && !hasToken) {
      router.replace('/login');
    }
  }, [isAuthenticated, isLoading, pathname, router]);

  if (isLoading) return null;
  return <>{children}</>;
}
