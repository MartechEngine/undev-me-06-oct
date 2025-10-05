"use client";

import { createContext } from "react";

export type EvidenceItem = {
  id: string;
  title: string;
  source: string; // e.g., "SERP", "GSC", "Crawl", "PSI"
  url?: string;
  timestamp: string; // ISO
  ttlMinutes?: number; // for TTL badge
};

export type EvidenceDrawerOptions = {
  title?: string;
  description?: string;
  preselectIds?: string[];
  onAttach?: (selected: EvidenceItem[]) => void;
};

type EvidenceDrawerContextValue = {
  isOpen: boolean;
  items: EvidenceItem[];
  selectedIds: Set<string>;
  open: (items?: EvidenceItem[], options?: EvidenceDrawerOptions) => void;
  close: () => void;
  setItems: (items: EvidenceItem[]) => void;
  toggleSelect: (id: string) => void;
};

export const EvidenceDrawerContext = createContext<EvidenceDrawerContextValue | null>(null);

export type { EvidenceDrawerContextValue };
