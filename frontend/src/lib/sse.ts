// SSE utility for real-time scan progress and dashboard events
"use client";
import { apiClient } from '@/lib/api';
import { createOfflineQueue } from '@/lib/offlineQueue';
const SSE_BASE_URL = process.env.NEXT_PUBLIC_SSE_BASE_URL || 'http://localhost:8000';

export interface SSEEvent {
  id?: string;
  event?: string;
  data: unknown;
  timestamp?: string;
}

export interface SSEOptions {
  onMessage?: (event: SSEEvent) => void;
  onError?: (error: Event) => void;
  onOpen?: (event: Event) => void;
  onClose?: (event: Event) => void;
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
  withCredentials?: boolean;
}

export class SSEClient {
  private eventSource: EventSource | null = null;
  private url: string;
  private options: SSEOptions;
  private reconnectAttempts = 0;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private isManuallyDisconnected = false;
  // Budget event batching (prevents UI thrash on rapid updates)
  private budgetBuffer: Record<string, unknown> = {};
  private budgetFlushTimer: ReturnType<typeof setTimeout> | null = null;
  // Offline queue for missed UI dispatches while disconnected
  private offlineQueue = createOfflineQueue<SSEEvent>();
  private queueEventsWhileDisconnected = false;
  // Error toast debounce to reduce noise during reconnect storms
  private lastErrorNotifiedAt: number | null = null;

  constructor(url: string, options: SSEOptions = {}) {
    this.url = url;
    this.options = {
      reconnectInterval: 3000, // 3 seconds
      maxReconnectAttempts: 10,
      ...options,
    };
  }

  connect(): void {
    if (this.eventSource) {
      this.disconnect();
    }

    this.isManuallyDisconnected = false;
    
    try {
      // Prefer cookies (withCredentials) or short-lived ticket-based URLs.
      // Query-token fallback is disabled by default for security; can be re-enabled explicitly via env.
      const allowQueryToken = (process.env.NEXT_PUBLIC_ALLOW_SSE_QUERY_TOKEN || 'false').toLowerCase() === 'true';
      const token = typeof window !== 'undefined' ? localStorage.getItem('auth_token') : null;
      const urlWithAuth = this.options.withCredentials
        ? this.url
        : (allowQueryToken && token ? `${this.url}?token=${encodeURIComponent(token)}` : this.url);
      
      this.eventSource = new EventSource(urlWithAuth, { withCredentials: this.options.withCredentials === true });

      this.eventSource.onopen = (event) => {
        console.log('SSE connection opened:', this.url);
        this.reconnectAttempts = 0;
        // Reset error debounce on successful connection
        this.lastErrorNotifiedAt = null;
        // Drain any queued events (generated while temporarily disconnected)
        this.queueEventsWhileDisconnected = false;
        this.offlineQueue.drain((e) => this.options.onMessage?.(e));
        this.options.onOpen?.(event);
      };

      this.eventSource.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          const sseEvent: SSEEvent = {
            id: event.lastEventId,
            data,
            timestamp: new Date().toISOString(),
          };
          this.options.onMessage?.(sseEvent);
        } catch (error) {
          console.error('Failed to parse SSE message:', error);
        }
      };

      this.eventSource.onerror = (event) => {
        console.warn('SSE connection issue:', { url: this.url, readyState: this.eventSource?.readyState });
        // If offline or connection closed, start queueing events for replay on reconnect
        try {
          if (typeof navigator !== 'undefined' && navigator.onLine === false) {
            this.queueEventsWhileDisconnected = true;
          }
        } catch {}
        if (this.eventSource && this.eventSource.readyState === EventSource.CLOSED) {
          this.queueEventsWhileDisconnected = true;
        }
        // Debounce error notifications (default 5s)
        const now = Date.now();
        const debounceMs = Number(process.env.NEXT_PUBLIC_SSE_ERROR_DEBOUNCE_MS || 5000);
        if (this.lastErrorNotifiedAt === null || (now - this.lastErrorNotifiedAt) > debounceMs) {
          this.lastErrorNotifiedAt = now;
          this.options.onError?.(event);
        }
        
        if (!this.isManuallyDisconnected) {
          this.handleReconnect();
        }
      };

      // Listen for specific event types
      this.setupEventListeners();

    } catch {
      console.warn('Failed to create SSE connection');
      this.handleReconnect();
    }
  }

  private setupEventListeners(): void {
    if (!this.eventSource) return;

    // Scan progress events
    // Backend emits typed events: 'scan_status' and 'scan_progress'
    this.eventSource.addEventListener('scan_status', (event) => {
      this.handleTypedEvent('scan_status', event as MessageEvent);
    });
    this.eventSource.addEventListener('scan_progress', (event) => {
      this.handleTypedEvent('scan_progress', event as MessageEvent);
    });

    // Connection lifecycle (useful for debugging UI)
    this.eventSource.addEventListener('connected', (event) => {
      this.handleTypedEvent('connected', event as MessageEvent);
    });
    this.eventSource.addEventListener('connecting', (event) => {
      this.handleTypedEvent('connecting', event as MessageEvent);
    });
    this.eventSource.addEventListener('events_unavailable', (event) => {
      this.handleTypedEvent('events_unavailable', event as MessageEvent);
    });
    this.eventSource.addEventListener('scan_started', (event) => {
      this.handleTypedEvent('scan_started', event);
    });
    this.eventSource.addEventListener('SCAN_STARTED', (event) => {
      this.handleTypedEvent('SCAN_STARTED', event);
    });

    this.eventSource.addEventListener('stage_changed', (event) => {
      this.handleTypedEvent('stage_changed', event);
    });
    this.eventSource.addEventListener('STAGE_CHANGED', (event) => {
      this.handleTypedEvent('STAGE_CHANGED', event);
    });

    this.eventSource.addEventListener('scan_completed', (event) => {
      this.handleTypedEvent('scan_completed', event);
    });
    this.eventSource.addEventListener('SCAN_COMPLETED', (event) => {
      this.handleTypedEvent('SCAN_COMPLETED', event);
    });

    this.eventSource.addEventListener('scan_failed', (event) => {
      this.handleTypedEvent('scan_failed', event);
    });
    this.eventSource.addEventListener('SCAN_FAILED', (event) => {
      this.handleTypedEvent('SCAN_FAILED', event);
    });

    // Dashboard events
    // Legacy aliases
    this.eventSource.addEventListener('balance_updated', (event) => {
      this.handleTypedEvent('balance_updated', event);
    });
    this.eventSource.addEventListener('BALANCE_UPDATED', (event) => {
      this.handleTypedEvent('BALANCE_UPDATED', event);
    });
    // Canonical event names from SSEEventType
    this.eventSource.addEventListener('budget_updated', (event) => {
      this.handleTypedEvent('budget_updated', event);
    });
    this.eventSource.addEventListener('BUDGET_UPDATED', (event) => {
      this.handleTypedEvent('BUDGET_UPDATED', event);
    });
    this.eventSource.addEventListener('CREDIT_CONSUMED', (event) => {
      this.handleTypedEvent('CREDIT_CONSUMED', event);
    });
    this.eventSource.addEventListener('CREDIT_RESERVED', (event) => {
      this.handleTypedEvent('CREDIT_RESERVED', event);
    });
    this.eventSource.addEventListener('CREDIT_REFUNDED', (event) => {
      this.handleTypedEvent('CREDIT_REFUNDED', event);
    });

    this.eventSource.addEventListener('heartbeat', (event) => {
      this.handleTypedEvent('heartbeat', event);
    });
    this.eventSource.addEventListener('HEARTBEAT', (event) => {
      this.handleTypedEvent('HEARTBEAT', event);
    });
  }

  private handleTypedEvent(eventType: string, event: MessageEvent): void {
    try {
      const data = JSON.parse(event.data);

      // Coalesce budget updates by (project_id,envelope_id) and flush on a short debounce
      if (eventType === 'BUDGET_UPDATED' || eventType === 'budget_updated') {
        const projectId = (data && (data.project_id ?? data.projectId)) as string | number | undefined;
        const envelopeId = (data && (data.envelope_id ?? data.envelopeId)) as string | undefined;
        const key = `${projectId ?? 'p'}:${envelopeId ?? 'env'}`;
        this.budgetBuffer[key] = data;
        if (!this.budgetFlushTimer) {
          this.budgetFlushTimer = setTimeout(() => this.flushBudgetBuffer(), 250);
        }
        return;
      }

      const sseEvent: SSEEvent = {
        id: event.lastEventId,
        event: eventType,
        data,
        timestamp: new Date().toISOString(),
      };
      if (this.queueEventsWhileDisconnected) {
        this.offlineQueue.enqueue(sseEvent);
      } else {
        this.options.onMessage?.(sseEvent);
      }
    } catch (error) {
      console.error(`Failed to parse ${eventType} event:`, error);
    }
  }

  private flushBudgetBuffer(): void {
    this.budgetFlushTimer = null;
    const entries = Object.values(this.budgetBuffer);
    this.budgetBuffer = {};
    for (const data of entries) {
      const sseEvent: SSEEvent = {
        id: undefined,
        event: 'BUDGET_UPDATED',
        data,
        timestamp: new Date().toISOString(),
      };
      if (this.queueEventsWhileDisconnected) {
        this.offlineQueue.enqueue(sseEvent);
      } else {
        this.options.onMessage?.(sseEvent);
      }
    }
  }

  private handleReconnect(): void {
    if (this.isManuallyDisconnected) return;
    
    if (this.reconnectAttempts >= (this.options.maxReconnectAttempts || 10)) {
      console.warn('Max SSE reconnection attempts reached');
      return;
    }

    this.reconnectAttempts++;
    const delay = Math.min(
      this.options.reconnectInterval! * Math.pow(2, this.reconnectAttempts - 1),
      30000 // Max 30 seconds
    );

    console.log(`Attempting to reconnect in ${delay}ms (attempt ${this.reconnectAttempts})`);

    this.reconnectTimer = setTimeout(() => {
      this.connect();
    }, delay);
  }

  disconnect(): void {
    this.isManuallyDisconnected = true;
    
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }

    if (this.eventSource) {
      this.eventSource.close();
      this.eventSource = null;
    }

    this.options.onClose?.(new Event('close'));
  }

  getReadyState(): number {
    return this.eventSource?.readyState ?? EventSource.CLOSED;
  }

  getReconnectAttempts(): number {
    return this.reconnectAttempts;
  }
}

// Convenience functions for common SSE endpoints
export const createScanProgressSSE = (projectId: string, scanId: string, options: SSEOptions = {}) => {
  const url = `${SSE_BASE_URL}/api/v1/sse/projects/${projectId}/scans/${scanId}/events`;
  return new SSEClient(url, options);
};

// Ticket-based helper for secure SSE (no token in URL); caller must await
export const createScanProgressSSEWithTicket = async (projectId: string, scanId: string, options: SSEOptions = {}) => {
  const resp = await apiClient.post<{ ticket: string; expires_at: string }>(`/api/v1/sse/ticket`);
  const ticket = resp.data.ticket;
  const url = `${SSE_BASE_URL}/api/v1/sse/projects/${projectId}/scans/${scanId}/events?ticket=${encodeURIComponent(ticket)}`;
  return new SSEClient(url, { ...options, withCredentials: false });
};

export const createDashboardSSE = (projectId: string, options: SSEOptions = {}) => {
  const url = `${SSE_BASE_URL}/api/v1/projects/${projectId}/dashboard/events`;
  return new SSEClient(url, { withCredentials: true, ...options });
};

// Market Explorer analysis events
export const createMarketExplorerSSE = (explorerId: string, options: SSEOptions = {}) => {
  const url = `${SSE_BASE_URL}/api/v1/market-explorer/analyses/${explorerId}/events`;
  return new SSEClient(url, { withCredentials: true, ...options });
};

// React hook for SSE connections
import { useEffect, useRef, useState, useCallback } from 'react';

export interface UseSSEOptions extends SSEOptions {
  autoConnect?: boolean;
  offlineHandling?: boolean; // Enable automatic pause/resume on network changes
}

export interface SSEConnectionStatus {
  isConnected: boolean;
  isConnecting: boolean;
  reconnectAttempts: number;
  isOffline: boolean;
  lastHeartbeat?: Date;
}

export const useSSE = (url: string, options: UseSSEOptions = {}) => {
  const [connectionStatus, setConnectionStatus] = useState<SSEConnectionStatus>({
    isConnected: false,
    isConnecting: false,
    reconnectAttempts: 0,
    isOffline: false,
  });
  const [lastEvent, setLastEvent] = useState<SSEEvent | null>(null);
  const [error, setError] = useState<Event | null>(null);
  const clientRef = useRef<SSEClient | null>(null);
  const optionsRef = useRef<UseSSEOptions>(options);
  const wasOfflineRef = useRef(false);

  // Keep latest options available for callbacks without forcing reconnects
  useEffect(() => {
    optionsRef.current = options;
  }, [options]);

  const autoConnect = options.autoConnect;
  const offlineHandling = options.offlineHandling !== false;

  // Network status detection
  useEffect(() => {
    if (!offlineHandling) return;

    const handleOnline = () => {
      console.log('Network back online, attempting SSE reconnection');
      setConnectionStatus(prev => ({ ...prev, isOffline: false }));
      wasOfflineRef.current = false;
      if (clientRef.current && autoConnect !== false) {
        clientRef.current.connect();
      }
    };

    const handleOffline = () => {
      console.log('Network offline, pausing SSE connection');
      setConnectionStatus(prev => ({ ...prev, isOffline: true }));
      wasOfflineRef.current = true;
      if (clientRef.current) {
        clientRef.current.disconnect();
      }
    };

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    // Initial offline check
    if (!navigator.onLine) {
      handleOffline();
    }

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, [offlineHandling, autoConnect]);

  useEffect(() => {
    if (!url) {
      // If URL becomes empty, disconnect any existing client
      if (clientRef.current) {
        clientRef.current.disconnect();
        clientRef.current = null;
      }
      return;
    }

    // Skip connection if offline and offline handling is enabled
    if (connectionStatus.isOffline && offlineHandling) {
      return;
    }

    const client = new SSEClient(url, {
      ...optionsRef.current,
      onOpen: (event) => {
        setConnectionStatus(prev => ({ ...prev, isConnected: true, isConnecting: false, reconnectAttempts: 0 }));
        setError(null);
        optionsRef.current.onOpen?.(event);
      },
      onMessage: (event) => {
        setLastEvent(event);
        // Track heartbeat for connection status
        if (event.event?.toLowerCase().includes('heartbeat')) {
          setConnectionStatus(prev => ({ ...prev, lastHeartbeat: new Date() }));
        }
        optionsRef.current.onMessage?.(event);
      },
      onError: (event) => {
        setError(event);
        setConnectionStatus(prev => ({ 
          ...prev, 
          isConnected: false, 
          isConnecting: false,
          reconnectAttempts: clientRef.current?.getReconnectAttempts() ?? prev.reconnectAttempts
        }));
        optionsRef.current.onError?.(event);
      },
      onClose: (event) => {
        setConnectionStatus(prev => ({ 
          ...prev, 
          isConnected: false, 
          isConnecting: false,
          reconnectAttempts: clientRef.current?.getReconnectAttempts() ?? prev.reconnectAttempts
        }));
        optionsRef.current.onClose?.(event);
      },
    });

    clientRef.current = client;

    if (autoConnect !== false && !connectionStatus.isOffline) {
      setConnectionStatus(prev => ({ ...prev, isConnecting: true }));
      client.connect();
    }

    return () => {
      client.disconnect();
      if (clientRef.current === client) {
        clientRef.current = null;
      }
    };
  }, [url, autoConnect, connectionStatus.isOffline, offlineHandling]);

  const connect = useCallback(() => {
    if (connectionStatus.isOffline && offlineHandling) {
      console.warn('Cannot connect SSE while offline');
      return;
    }
    setConnectionStatus(prev => ({ ...prev, isConnecting: true }));
    clientRef.current?.connect();
  }, [connectionStatus.isOffline, offlineHandling]);

  const disconnect = useCallback(() => {
    clientRef.current?.disconnect();
    setConnectionStatus(prev => ({ ...prev, isConnected: false, isConnecting: false }));
  }, []);

  return {
    ...connectionStatus,
    lastEvent,
    error,
    connect,
    disconnect,
    client: clientRef.current,
  };
};

// Specialized hooks for common use cases
export const useScanProgress = (projectId: string, scanId: string, options: UseSSEOptions = {}) => {
  const url = `${SSE_BASE_URL}/api/v1/sse/projects/${projectId}/scans/${scanId}/events`;
  return useSSE(url, options);
};

export const useDashboardEvents = (projectId: string, options: UseSSEOptions = {}) => {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const resp = await apiClient.post<{ ticket: string; expires_at: string }>(`/api/v1/sse/ticket`);
        const ticket = resp.data.ticket;
        const nextUrl = `${SSE_BASE_URL}/api/v1/projects/${projectId}/dashboard/events?ticket=${encodeURIComponent(ticket)}`;
        if (!cancelled) setUrl(nextUrl);
      } catch {
        console.warn('Dashboard events SSE ticket unavailable');
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [projectId]);

  const merged: UseSSEOptions = { 
    ...options, 
    withCredentials: false, 
    offlineHandling: options.offlineHandling !== false, // Enable offline handling by default
    autoConnect: Boolean(url) && (options.autoConnect !== false) 
  };
  return useSSE(url ?? '', merged);
};

export const useMarketExplorerEvents = (explorerId: string, options: UseSSEOptions = {}) => {
  const url = `${SSE_BASE_URL}/api/v1/market-explorer/analyses/${explorerId}/events`;
  return useSSE(url, { withCredentials: true, ...options });
};

// Ticket-based hook variant: obtains a short-lived ticket then connects
export const useScanProgressWithTicket = (projectId: string, scanId: string, options: UseSSEOptions = {}) => {
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const resp = await apiClient.post<{ ticket: string; expires_at: string }>(`/api/v1/sse/ticket`);
        const ticket = resp.data.ticket;
        const nextUrl = `${SSE_BASE_URL}/api/v1/sse/projects/${projectId}/scans/${scanId}/events?ticket=${encodeURIComponent(ticket)}`;
        if (!cancelled) setUrl(nextUrl);
      } catch (e) {
        // Surface via standard error handling path of useSSE by never connecting
        console.error('Failed to fetch SSE ticket', e);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [projectId, scanId]);

  const merged: UseSSEOptions = { ...options, withCredentials: false, autoConnect: Boolean(url) && (options.autoConnect !== false) };
  return useSSE(url ?? '', merged);
};
