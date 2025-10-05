"use client";

import React from "react";
import { useRouter, useSearchParams } from "next/navigation";

export type ScanContextValue = {
  activeScanId?: string;
  setScanId: (id?: string) => void;
};

const ScanContext = React.createContext<ScanContextValue | undefined>(undefined);

const MODE = (process.env.NEXT_PUBLIC_SCAN_CONTEXT_MODE || "url_local").toLowerCase();
const STORAGE_KEY = "dcs_scan_context";
const TTL_MS = 14 * 24 * 60 * 60 * 1000; // 14 days

function loadLocal(): string | undefined {
  if (typeof window === "undefined") return undefined;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) return undefined;
    const parsed = JSON.parse(raw) as { scanId?: string; ts?: number };
    if (!parsed?.scanId) return undefined;
    if (typeof parsed?.ts === "number" && Date.now() - parsed.ts > TTL_MS) {
      window.localStorage.removeItem(STORAGE_KEY);
      return undefined;
    }
    return parsed.scanId;
  } catch {
    return undefined;
  }
}

function saveLocal(scanId?: string) {
  if (typeof window === "undefined") return;
  try {
    if (!scanId) {
      window.localStorage.removeItem(STORAGE_KEY);
      return;
    }
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify({ scanId, ts: Date.now() }));
  } catch {}
}

export function ScanContextProvider({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const [activeScanId, setActiveScanId] = React.useState<string | undefined>(() => {
    const idFromUrl = searchParams?.get("scanId") || undefined;
    if (idFromUrl) return idFromUrl;
    if (MODE === "url_local") return loadLocal();
    return undefined;
  });

  // Mirror to localStorage in dev mode
  React.useEffect(() => {
    if (MODE === "url_local") saveLocal(activeScanId);
  }, [activeScanId]);

  const setScanId = React.useCallback(
    (id?: string) => {
      setActiveScanId(id);
      // Update URL param without adding to history
      const params = new URLSearchParams(searchParams?.toString() || "");
      if (!id) params.delete("scanId");
      else params.set("scanId", id);
      // Preserve path; replace only search
      const nextUrl = `${window.location.pathname}${params.toString() ? `?${params.toString()}` : ""}`;
      router.replace(nextUrl);
    },
    [router, searchParams]
  );

  const value = React.useMemo<ScanContextValue>(() => ({ activeScanId, setScanId }), [activeScanId, setScanId]);

  return <ScanContext.Provider value={value}>{children}</ScanContext.Provider>;
}

export function useScanContext(): ScanContextValue {
  const ctx = React.useContext(ScanContext);
  if (!ctx) throw new Error("useScanContext must be used within ScanContextProvider");
  return ctx;
}
