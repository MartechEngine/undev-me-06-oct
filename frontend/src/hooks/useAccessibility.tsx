"use client";

import React, { createContext, useContext, useEffect, useRef, useState } from 'react';

// Accessibility context for global state
interface AccessibilityContextType {
  announce: (message: string, priority?: 'polite' | 'assertive') => void;
  skipToContent: () => void;
  focusTrapActive: boolean;
  setFocusTrapActive: (active: boolean) => void;
}

export const AccessibilityContext = createContext<AccessibilityContextType | null>(null);

export const useAccessibility = () => {
  const context = useContext(AccessibilityContext);
  if (!context) {
    return {
      announce: () => undefined,
      skipToContent: () => undefined,
      focusTrapActive: false,
      setFocusTrapActive: () => undefined,
    } satisfies AccessibilityContextType;
  }
  return context;
};

// Screen reader announcements hook
export const useScreenReader = () => {
  const [announcements, setAnnouncements] = useState<string[]>([]);

  const announce = (message: string, priority: 'polite' | 'assertive' = 'polite') => {
    setAnnouncements(prev => [...prev, message]);

    // Remove announcement after it's been read
    setTimeout(() => {
      setAnnouncements(prev => prev.slice(1));
    }, 1000);
  };

  return { announce, announcements };
};

// Focus management hook
export const useFocusManagement = () => {
  const [focusedElement, setFocusedElement] = useState<HTMLElement | null>(null);
  const focusRef = useRef<HTMLElement>(null);

  const focusElement = (element: HTMLElement | null) => {
    if (element) {
      element.focus();
      setFocusedElement(element);
    }
  };

  const focusNext = () => {
    if (!focusRef.current) return;

    const focusableElements = focusRef.current.querySelectorAll(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );

    const currentIndex = Array.from(focusableElements).indexOf(document.activeElement as Element);
    const nextIndex = (currentIndex + 1) % focusableElements.length;
    const nextElement = focusableElements[nextIndex] as HTMLElement;

    focusElement(nextElement);
  };

  const focusPrevious = () => {
    if (!focusRef.current) return;

    const focusableElements = focusRef.current.querySelectorAll(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );

    const currentIndex = Array.from(focusableElements).indexOf(document.activeElement as Element);
    const previousIndex = currentIndex <= 0 ? focusableElements.length - 1 : currentIndex - 1;
    const previousElement = focusableElements[previousIndex] as HTMLElement;

    focusElement(previousElement);
  };

  return {
    focusedElement,
    focusElement,
    focusNext,
    focusPrevious,
    focusRef,
  };
};

// Keyboard navigation hook
export const useKeyboardNavigation = (options: {
  onEscape?: () => void;
  onEnter?: () => void;
  onSpace?: () => void;
  onArrowUp?: () => void;
  onArrowDown?: () => void;
  onArrowLeft?: () => void;
  onArrowRight?: () => void;
  onTab?: () => void;
}) => {
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      switch (event.key) {
        case 'Escape':
          options.onEscape?.();
          break;
        case 'Enter':
          options.onEnter?.();
          break;
        case ' ':
          if (event.target !== document.activeElement || (event.target as HTMLElement)?.tagName !== 'BUTTON') {
            options.onSpace?.();
          }
          break;
        case 'ArrowUp':
          options.onArrowUp?.();
          break;
        case 'ArrowDown':
          options.onArrowDown?.();
          break;
        case 'ArrowLeft':
          options.onArrowLeft?.();
          break;
        case 'ArrowRight':
          options.onArrowRight?.();
          break;
        case 'Tab':
          options.onTab?.();
          break;
      }
    };

    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [options]);
};

// Skip to content component
export const SkipToContent = ({ targetId = 'main-content' }: { targetId?: string }) => {
  const skipToContent = () => {
    const target = document.getElementById(targetId);
    if (target) {
      target.focus();
      target.scrollIntoView({ behavior: 'smooth' });
    }
  };

  return (
    <a
      href={`#${targetId}`}
      onClick={(e) => {
        e.preventDefault();
        skipToContent();
      }}
      className="sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 focus:z-50 focus:px-4 focus:py-2 focus:bg-primary focus:text-primary-foreground focus:rounded-md"
    >
      Skip to main content
    </a>
  );
};

// Accessible button component
interface AccessibleButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  'aria-label'?: string;
  'aria-describedby'?: string;
  'aria-expanded'?: boolean;
  'aria-controls'?: string;
}

export const AccessibleButton = React.forwardRef<HTMLButtonElement, AccessibleButtonProps>(
  ({ className, children, ...props }, ref) => {
    return (
      <button
        ref={ref}
        className={`focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2 ${className || ''}`}
        {...props}
      >
        {children}
      </button>
    );
  }
);
AccessibleButton.displayName = 'AccessibleButton';

// Accessible modal/dialog component
interface AccessibleModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  description?: string;
  children: React.ReactNode;
  className?: string;
}

export const AccessibleModal = ({
  isOpen,
  onClose,
  title,
  description,
  children,
  className
}: AccessibleModalProps) => {
  const modalRef = useRef<HTMLDivElement>(null);
  const { focusElement } = useFocusManagement();

  useEffect(() => {
    if (isOpen && modalRef.current) {
      // Focus the first focusable element in the modal
      const firstFocusable = modalRef.current.querySelector(
        'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
      ) as HTMLElement;
      if (firstFocusable) {
        firstFocusable.focus();
      }
    }
  }, [isOpen]);

  useKeyboardNavigation({
    onEscape: onClose,
  });

  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-title"
      aria-describedby={description ? "modal-description" : undefined}
      onClick={onClose}
    >
      <div
        ref={modalRef}
        className={`bg-background p-6 rounded-lg shadow-lg max-w-md w-full mx-4 ${className || ''}`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex justify-between items-start mb-4">
          <div>
            <h2 id="modal-title" className="text-lg font-semibold">
              {title}
            </h2>
            {description && (
              <p id="modal-description" className="text-sm text-muted-foreground mt-1">
                {description}
              </p>
            )}
          </div>
          <button
            onClick={onClose}
            className="text-muted-foreground hover:text-foreground focus:outline-none focus:ring-2 focus:ring-primary"
            aria-label="Close modal"
          >
            ×
          </button>
        </div>
        {children}
      </div>
    </div>
  );
};

// Accessible dropdown menu component
interface AccessibleDropdownProps {
  trigger: React.ReactNode;
  children: React.ReactNode;
  isOpen: boolean;
  onToggle: () => void;
  label: string;
}

export const AccessibleDropdown = ({
  trigger,
  children,
  isOpen,
  onToggle,
  label
}: AccessibleDropdownProps) => {
  const dropdownRef = useRef<HTMLDivElement>(null);

  useKeyboardNavigation({
    onEscape: () => onToggle(),
  });

  return (
    <div className="relative" ref={dropdownRef}>
      <div
        onClick={onToggle}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault();
            onToggle();
          }
        }}
        role="button"
        tabIndex={0}
        aria-expanded={isOpen}
        aria-haspopup="menu"
        aria-label={label}
        className="focus:outline-none focus:ring-2 focus:ring-primary focus:ring-offset-2 cursor-pointer"
      >
        {trigger}
      </div>

      {isOpen && (
        <div
          role="menu"
          aria-label={label}
          className="absolute right-0 mt-2 w-48 bg-background border border-border rounded-md shadow-lg z-50"
        >
          {children}
        </div>
      )}
    </div>
  );
};

// Focus trap hook for modals and dialogs
export const useFocusTrap = (isActive: boolean) => {
  const containerRef = useRef<HTMLElement>(null);

  useEffect(() => {
    if (!isActive || !containerRef.current) return;

    const container = containerRef.current;
    const focusableElements = container.querySelectorAll(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );

    const firstElement = focusableElements[0] as HTMLElement;
    const lastElement = focusableElements[focusableElements.length - 1] as HTMLElement;

    const handleTabKey = (e: KeyboardEvent) => {
      if (e.key !== 'Tab') return;

      if (e.shiftKey) {
        if (document.activeElement === firstElement) {
          e.preventDefault();
          lastElement.focus();
        }
      } else {
        if (document.activeElement === lastElement) {
          e.preventDefault();
          firstElement.focus();
        }
      }
    };

    container.addEventListener('keydown', handleTabKey);

    return () => {
      container.removeEventListener('keydown', handleTabKey);
    };
  }, [isActive]);

  return containerRef;
};

// Screen reader only text component
export const ScreenReaderOnly = ({ children, className }: { children: React.ReactNode; className?: string }) => (
  <span className={`sr-only ${className || ''}`}>
    {children}
  </span>
);

// Live region for dynamic content announcements
export const LiveRegion = ({ children, priority = 'polite' }: { children: React.ReactNode; priority?: 'polite' | 'assertive' }) => (
  <div
    aria-live={priority}
    aria-atomic="true"
    className="sr-only"
  >
    {children}
  </div>
);

// High contrast mode detection
export const useHighContrast = () => {
  const [isHighContrast, setIsHighContrast] = useState(false);

  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-contrast: high)');
    setIsHighContrast(mediaQuery.matches);

    const handleChange = (e: MediaQueryListEvent) => {
      setIsHighContrast(e.matches);
    };

    mediaQuery.addEventListener('change', handleChange);
    return () => mediaQuery.removeEventListener('change', handleChange);
  }, []);

  return isHighContrast;
};

// Reduced motion detection
export const useReducedMotion = () => {
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(false);

  useEffect(() => {
    const mediaQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
    setPrefersReducedMotion(mediaQuery.matches);

    const handleChange = (e: MediaQueryListEvent) => {
      setPrefersReducedMotion(e.matches);
    };

    mediaQuery.addEventListener('change', handleChange);
    return () => mediaQuery.removeEventListener('change', handleChange);
  }, []);

  return prefersReducedMotion;
};
