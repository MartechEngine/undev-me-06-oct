"use client";

import React, { createContext, useContext, useEffect, useState, useCallback, useRef } from 'react';
import { useAccessibility } from '@/hooks/useAccessibility';

// Session timeout context
interface SessionTimeoutContextType {
  showWarning: (timeoutMs: number) => void;
  hideWarning: () => void;
  extendSession: () => void;
  isWarningVisible: boolean;
  timeRemaining: number;
  isSessionActive: boolean;
}

const SessionTimeoutContext = createContext<SessionTimeoutContextType | null>(null);

export const useSessionTimeout = () => {
  const context = useContext(SessionTimeoutContext);
  if (!context) {
    throw new Error('useSessionTimeout must be used within SessionTimeoutProvider');
  }
  return context;
};

// Session timeout hook
export const useSessionTimeoutManager = () => {
  const [isWarningVisible, setIsWarningVisible] = useState(false);
  const [timeRemaining, setTimeRemaining] = useState(0);
  const [isSessionActive, setIsSessionActive] = useState(true);
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);
  const countdownRef = useRef<NodeJS.Timeout | null>(null);

  const showWarning = useCallback((timeoutMs: number) => {
    setIsSessionActive(true);
    setIsWarningVisible(true);
    setTimeRemaining(Math.floor(timeoutMs / 1000));

    // Start countdown
    countdownRef.current = setInterval(() => {
      setTimeRemaining(prev => {
        if (prev <= 1) {
          setIsSessionActive(false);
          setIsWarningVisible(false);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
  }, []);

  const hideWarning = useCallback(() => {
    setIsWarningVisible(false);
    setIsSessionActive(true);
    if (countdownRef.current) {
      clearInterval(countdownRef.current);
      countdownRef.current = null;
    }
  }, []);

  const extendSession = useCallback(() => {
    hideWarning();
    // Notify parent component to reset the session timer
    if (typeof window !== 'undefined') {
      window.dispatchEvent(new CustomEvent('session-extended'));
    }
  }, [hideWarning]);

  useEffect(() => {
    return () => {
      const t = timeoutRef.current;
      const c = countdownRef.current;
      if (t) clearTimeout(t);
      if (c) clearInterval(c);
      timeoutRef.current = null;
      countdownRef.current = null;
    };
  }, []);

  const contextValue: SessionTimeoutContextType = {
    showWarning,
    hideWarning,
    extendSession,
    isWarningVisible,
    timeRemaining,
    isSessionActive,
  };

  return contextValue;
};

// Session timeout modal component
interface SessionTimeoutModalProps {
  isOpen: boolean;
  onClose: () => void;
  onExtend: () => void;
  timeRemaining: number;
  onLogout?: () => void;
}

export const SessionTimeoutModal = ({
  isOpen,
  onClose,
  onExtend,
  timeRemaining,
  onLogout
}: SessionTimeoutModalProps) => {
  const minutes = Math.floor(timeRemaining / 60);
  const seconds = timeRemaining % 60;
  const { announce } = useAccessibility();

  useEffect(() => {
    if (isOpen) {
      announce('Session timeout warning: Your session will expire soon. Please extend or logout.', 'assertive');
    }
  }, [isOpen, announce]);

  if (!isOpen) return null;

  const handleExtend = () => {
    onExtend();
    announce('Session extended successfully.', 'polite');
  };

  const handleLogout = () => {
    onLogout?.();
    announce('Logged out successfully.', 'polite');
  };

  return (
    <div
      className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/50"
      role="dialog"
      aria-modal="true"
      aria-labelledby="session-timeout-title"
      aria-describedby="session-timeout-description"
    >
      <div className="bg-background border border-border rounded-lg shadow-lg p-6 max-w-md w-full mx-4">
        <div className="text-center space-y-4">
          <div className="flex items-center justify-center w-12 h-12 mx-auto bg-yellow-100 dark:bg-yellow-900/20 rounded-full">
            <svg
              className="w-6 h-6 text-yellow-600 dark:text-yellow-400"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
              xmlns="http://www.w3.org/2000/svg"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z"
              />
            </svg>
          </div>

          <div>
            <h2
              id="session-timeout-title"
              className="text-lg font-semibold text-foreground"
            >
              Session Timeout Warning
            </h2>
            <p
              id="session-timeout-description"
              className="text-sm text-muted-foreground mt-2"
            >
              Your session will expire due to inactivity. You have{' '}
              <span className="font-medium text-foreground">
                {minutes}:{seconds.toString().padStart(2, '0')}
              </span>{' '}
              remaining.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row gap-3 justify-center">
            <button
              onClick={handleExtend}
              className="px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90 focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2"
            >
              Extend Session
            </button>

            {onLogout && (
              <button
                onClick={handleLogout}
                className="px-4 py-2 bg-secondary text-secondary-foreground rounded-md hover:bg-secondary/80 focus:outline-none focus:ring-2 focus:ring-secondary focus:ring-offset-2"
              >
                Logout Now
              </button>
            )}

            <button
              onClick={onClose}
              className="px-4 py-2 border border-border rounded-md hover:bg-muted focus:outline-none focus:ring-2 focus:ring-border focus:ring-offset-2"
            >
              Dismiss
            </button>
          </div>

          <p className="text-xs text-muted-foreground">
            Tip: Any activity on the page will automatically extend your session.
          </p>
        </div>
      </div>
    </div>
  );
};

// Session timeout provider component
interface SessionTimeoutProviderProps {
  children: React.ReactNode;
  timeoutMinutes?: number;
  warningMinutes?: number;
  onTimeout?: () => void;
  onExtend?: () => void;
}

export const SessionTimeoutProvider = ({
  children,
  timeoutMinutes = 30,
  warningMinutes = 5,
  onTimeout,
  onExtend,
}: SessionTimeoutProviderProps) => {
  const timeoutManager = useSessionTimeoutManager();
  const timeoutRef = useRef<NodeJS.Timeout | null>(null);
  const warningTimeoutRef = useRef<NodeJS.Timeout | null>(null);
  const lastActivityRef = useRef<number>(Date.now());

  const resetTimers = useCallback(() => {
    lastActivityRef.current = Date.now();

    // Clear existing timers
    if (timeoutRef.current) {
      clearTimeout(timeoutRef.current);
      timeoutRef.current = null;
    }
    if (warningTimeoutRef.current) {
      clearTimeout(warningTimeoutRef.current);
      warningTimeoutRef.current = null;
    }

    const timeoutMs = timeoutMinutes * 60 * 1000;
    const warningMs = warningMinutes * 60 * 1000;

    // Set warning timer
    warningTimeoutRef.current = setTimeout(() => {
      timeoutManager.showWarning(timeoutMs);
    }, timeoutMs - warningMs);

    // Set session timeout timer
    timeoutRef.current = setTimeout(() => {
      timeoutManager.hideWarning();
      onTimeout?.();
    }, timeoutMs);
  }, [timeoutMinutes, warningMinutes, timeoutManager, onTimeout]);

  const extendSession = useCallback(() => {
    timeoutManager.extendSession();
    onExtend?.();
    resetTimers();
  }, [timeoutManager, onExtend, resetTimers]);

  // Activity detection
  useEffect(() => {
    const handleActivity = () => {
      // Only reset if warning is not showing to avoid interrupting user
      if (!timeoutManager.isWarningVisible) {
        resetTimers();
      }
    };

    const events = ['mousedown', 'keydown', 'scroll', 'touchstart', 'click', 'mousemove'];
    events.forEach(event => {
      document.addEventListener(event, handleActivity, { passive: true });
    });

    // Listen for session extension events
    const handleSessionExtended = () => {
      extendSession();
    };

    window.addEventListener('session-extended', handleSessionExtended);

    // Initialize timers
    resetTimers();

    return () => {
      events.forEach(event => {
        document.removeEventListener(event, handleActivity);
      });
      window.removeEventListener('session-extended', handleSessionExtended);

      const t = timeoutRef.current;
      const w = warningTimeoutRef.current;
      if (t) clearTimeout(t);
      if (w) clearTimeout(w);
      timeoutRef.current = null;
      warningTimeoutRef.current = null;
    };
  }, [resetTimers, extendSession, timeoutManager.isWarningVisible]);

  const contextValue: SessionTimeoutContextType = {
    ...timeoutManager,
    extendSession,
  };

  return (
    <SessionTimeoutContext.Provider value={contextValue}>
      {children}

      <SessionTimeoutModal
        isOpen={timeoutManager.isWarningVisible}
        onClose={timeoutManager.hideWarning}
        onExtend={extendSession}
        timeRemaining={timeoutManager.timeRemaining}
        onLogout={onTimeout}
      />
    </SessionTimeoutContext.Provider>
  );
};
