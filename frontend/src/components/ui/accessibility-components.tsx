"use client";

import React, { useCallback, useEffect, useRef, useState } from 'react';
import { AccessibilityContext, useAccessibility } from '@/hooks/useAccessibility';

interface AccessibilityProviderProps {
  children: React.ReactNode;
  skipToContentTarget?: string;
}

export const AccessibilityProvider = ({
  children,
  skipToContentTarget = 'main-content'
}: AccessibilityProviderProps) => {
  const [announcements, setAnnouncements] = useState<string[]>([]);
  const [focusTrapActive, setFocusTrapActive] = useState(false);
  const announcementRef = useRef<HTMLDivElement>(null);

  // Screen reader announcements
  const announce = useCallback((message: string, priority: 'polite' | 'assertive' = 'polite') => {
    setAnnouncements(prev => [...prev, message]);

    // Remove announcement after screen reader has time to read it
    setTimeout(() => {
      setAnnouncements(prev => prev.slice(1));
    }, 1000);
  }, []);

  // Skip to content functionality
  const skipToContent = useCallback(() => {
    const target = document.getElementById(skipToContentTarget);
    if (target) {
      target.focus();
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
      announce('Skipped to main content', 'polite');
    }
  }, [skipToContentTarget, announce]);

  // Keyboard shortcut for skip to content (Alt + S)
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.altKey && event.key === 's') {
        event.preventDefault();
        skipToContent();
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [skipToContent]);

  const contextValue = {
    announce,
    skipToContent,
    focusTrapActive,
    setFocusTrapActive,
  };

  return (
    <AccessibilityContext.Provider value={contextValue}>
      {/* Screen reader live region */}
      <div
        ref={announcementRef}
        aria-live="polite"
        aria-atomic="true"
        className="sr-only"
      >
        {announcements.map((announcement, index) => (
          <div key={index}>{announcement}</div>
        ))}
      </div>

      {children}
    </AccessibilityContext.Provider>
  );
};

// Accessibility announcement component for dynamic content
export const AccessibilityAnnouncement = ({
  children,
  priority = 'polite'
}: {
  children: React.ReactNode;
  priority?: 'polite' | 'assertive';
}) => {
  const { announce } = useAccessibility();

  useEffect(() => {
    if (typeof children === 'string') {
      announce(children, priority);
    }
  }, [children, announce, priority]);

  return (
    <div aria-live={priority} aria-atomic="true" className="sr-only">
      {children}
    </div>
  );
};

// Focus management wrapper
interface FocusManagerProps {
  children: React.ReactNode;
  autoFocus?: boolean;
  restoreFocus?: boolean;
}

export const FocusManager = ({ children, autoFocus, restoreFocus }: FocusManagerProps) => {
  const previousFocusRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (autoFocus) {
      previousFocusRef.current = document.activeElement as HTMLElement;
    }

    return () => {
      if (restoreFocus && previousFocusRef.current) {
        previousFocusRef.current.focus();
      }
    };
  }, [autoFocus, restoreFocus]);

  return <>{children}</>;
};

// ARIA label wrapper for better screen reader support
interface ARIALabelProps {
  children: React.ReactNode;
  label: string;
  describedBy?: string;
}

export const ARIALabel = ({ children, label, describedBy }: ARIALabelProps) => (
  <div
    role="group"
    aria-label={label}
    aria-describedby={describedBy}
  >
    {children}
  </div>
);

// Keyboard navigation helper component
interface KeyboardNavigationProps {
  children: React.ReactNode;
  onEscape?: () => void;
  onEnter?: () => void;
  onSpace?: () => void;
  onArrowUp?: () => void;
  onArrowDown?: () => void;
  onArrowLeft?: () => void;
  onArrowRight?: () => void;
}

export const KeyboardNavigation = ({
  children,
  onEscape,
  onEnter,
  onSpace,
  onArrowUp,
  onArrowDown,
  onArrowLeft,
  onArrowRight,
}: KeyboardNavigationProps) => {
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      switch (event.key) {
        case 'Escape':
          onEscape?.();
          break;
        case 'Enter':
          onEnter?.();
          break;
        case ' ':
          if (event.target !== document.activeElement || (event.target as HTMLElement)?.tagName !== 'BUTTON') {
            onSpace?.();
          }
          break;
        case 'ArrowUp':
          onArrowUp?.();
          break;
        case 'ArrowDown':
          onArrowDown?.();
          break;
        case 'ArrowLeft':
          onArrowLeft?.();
          break;
        case 'ArrowRight':
          onArrowRight?.();
          break;
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [onEscape, onEnter, onSpace, onArrowUp, onArrowDown, onArrowLeft, onArrowRight]);

  return <>{children}</>;
};

// Accessible tooltip component
interface AccessibleTooltipProps {
  content: string;
  children: React.ReactNode;
  position?: 'top' | 'bottom' | 'left' | 'right';
}

export const AccessibleTooltip = ({ content, children, position = 'top' }: AccessibleTooltipProps) => {
  const [isVisible, setIsVisible] = useState(false);
  const tooltipRef = useRef<HTMLDivElement>(null);

  const positionClasses = {
    top: 'bottom-full left-1/2 transform -translate-x-1/2 mb-2',
    bottom: 'top-full left-1/2 transform -translate-x-1/2 mt-2',
    left: 'right-full top-1/2 transform -translate-y-1/2 mr-2',
    right: 'left-full top-1/2 transform -translate-y-1/2 ml-2',
  };

  return (
    <div className="relative inline-block">
      <div
        onMouseEnter={() => setIsVisible(true)}
        onMouseLeave={() => setIsVisible(false)}
        onFocus={() => setIsVisible(true)}
        onBlur={() => setIsVisible(false)}
        role="button"
        tabIndex={0}
        aria-describedby="tooltip"
        className="focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2"
      >
        {children}
      </div>

      {isVisible && (
        <div
          ref={tooltipRef}
          id="tooltip"
          role="tooltip"
          className={`absolute z-50 px-2 py-1 text-sm text-white bg-gray-900 rounded shadow-lg whitespace-nowrap ${positionClasses[position]}`}
        >
          {content}
          <div className="absolute left-1/2 transform -translate-x-1/2 w-0 h-0 border-l-4 border-r-4 border-t-4 border-transparent border-t-gray-900"></div>
        </div>
      )}
    </div>
  );
};

// Accessible form components
interface AccessibleFormProps {
  children: React.ReactNode;
  onSubmit?: (e: React.FormEvent) => void;
  ariaLabel?: string;
}

export const AccessibleForm = ({ children, onSubmit, ariaLabel }: AccessibleFormProps) => (
  <form
    onSubmit={onSubmit}
    role="form"
    aria-label={ariaLabel}
    className="space-y-4"
  >
    {children}
  </form>
);

interface AccessibleInputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  label: string;
  error?: string;
  required?: boolean;
  description?: string;
}

export const AccessibleInput = React.forwardRef<HTMLInputElement, AccessibleInputProps>(
  ({ label, error, required, description, id, ...props }, ref) => {
    const inputId = id || `input-${Math.random().toString(36).substr(2, 9)}`;

    return (
      <div className="space-y-2">
        <label
          htmlFor={inputId}
          className="block text-sm font-medium text-gray-700"
        >
          {label}
          {required && <span className="text-red-500 ml-1">*</span>}
        </label>

        {description && (
          <p className="text-sm text-gray-500" id={`${inputId}-description`}>
            {description}
          </p>
        )}

        <input
          ref={ref}
          id={inputId}
          aria-describedby={description ? `${inputId}-description` : undefined}
          aria-invalid={!!error}
          aria-required={required}
          className={`w-full px-3 py-2 border rounded-md focus:outline-none focus:ring-2 focus:ring-primary focus:border-transparent ${
            error ? 'border-red-500' : 'border-gray-300'
          }`}
          {...props}
        />

        {error && (
          <p className="text-sm text-red-600" id={`${inputId}-error`}>
            {error}
          </p>
        )}
      </div>
    );
  }
);
AccessibleInput.displayName = 'AccessibleInput';
