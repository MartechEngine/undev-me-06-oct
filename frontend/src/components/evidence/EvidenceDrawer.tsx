"use client";

import React, { useCallback, useMemo, useState } from "react";
import { Sheet, SheetContent, SheetDescription, SheetFooter, SheetHeader, SheetTitle } from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { EvidenceDrawerContext, EvidenceDrawerOptions, EvidenceItem, EvidenceDrawerContextValue } from "./evidence-context";

function ttlBadge(ttlMinutes?: number) {
  if (ttlMinutes == null) return null;
  const color = ttlMinutes > 60 ? "bg-emerald-500/15 text-emerald-400 border-emerald-500/30" : ttlMinutes > 0 ? "bg-amber-500/15 text-amber-400 border-amber-500/30" : "bg-red-500/15 text-red-400 border-red-500/30";
  return (
    <span className={`text-[10px] px-2 py-0.5 rounded-full border ${color}`}>TTL {ttlMinutes}m</span>
  );
}

export const EvidenceDrawerProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [isOpen, setIsOpen] = useState(false);
  const [items, setItems] = useState<EvidenceItem[]>([]);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [opts, setOpts] = useState<EvidenceDrawerOptions>({});
  const [query, setQuery] = useState("");

  const open = useCallback((newItems?: EvidenceItem[], options?: EvidenceDrawerOptions) => {
    if (newItems) setItems(newItems);
    setOpts(options ?? {});
    setSelectedIds(new Set(options?.preselectIds ?? []));
    setIsOpen(true);
  }, []);

  const close = useCallback(() => setIsOpen(false), []);

  const toggleSelect = useCallback((id: string) => {
    setSelectedIds(prev => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id); else next.add(id);
      return next;
    });
  }, []);

  const value = useMemo<EvidenceDrawerContextValue>(() => ({ isOpen, items, selectedIds, open, close, setItems, toggleSelect }), [isOpen, items, selectedIds, open, close, toggleSelect]);

  const filtered = useMemo(() => {
    if (!query) return items;
    const q = query.toLowerCase();
    return items.filter(i => i.title.toLowerCase().includes(q) || i.source.toLowerCase().includes(q));
  }, [items, query]);

  const handleAttach = useCallback(() => {
    if (opts?.onAttach) {
      const selected = items.filter(i => selectedIds.has(i.id));
      opts.onAttach(selected);
    }
    setIsOpen(false);
  }, [opts, items, selectedIds]);

  return (
    <EvidenceDrawerContext.Provider value={value}>
      {children}
      <Sheet open={isOpen} onOpenChange={setIsOpen}>
        <SheetContent side="right" className="w-full sm:max-w-xl">
          <SheetHeader>
            <SheetTitle>{opts.title ?? "Evidence Drawer"}</SheetTitle>
            <SheetDescription>{opts.description ?? "Attach evidence and citations from recent scans, SERP snapshots, and project memory."}</SheetDescription>
          </SheetHeader>

          <div className="mt-4 space-y-3">
            <Input
              placeholder="Search evidence (title, source)"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
            />

            <div className="max-h-[60vh] overflow-y-auto space-y-2 pr-1">
              {filtered.length === 0 ? (
                <div className="text-sm text-muted-foreground py-8 text-center border rounded-md">No evidence found</div>
              ) : (
                filtered.map(item => (
                  <div key={item.id} className={`flex items-center justify-between gap-3 p-3 rounded-md border ${selectedIds.has(item.id) ? "bg-primary/5 border-primary/30" : "bg-background/50"}`}>
                    <div className="min-w-0">
                      <div className="text-sm font-medium truncate">{item.title}</div>
                      <div className="text-xs text-muted-foreground truncate">
                        {item.source} • {new Date(item.timestamp).toLocaleString()} {item.url ? `• ${item.url}` : ""}
                      </div>
                      <div className="mt-1 flex items-center gap-2">
                        {ttlBadge(item.ttlMinutes)}
                        {item.source && (
                          <Badge variant="secondary" className="text-[10px]">{item.source}</Badge>
                        )}
                      </div>
                    </div>
                    <Button
                      variant={selectedIds.has(item.id) ? "default" : "outline"}
                      size="sm"
                      onClick={() => toggleSelect(item.id)}
                      className="whitespace-nowrap"
                    >
                      {selectedIds.has(item.id) ? "Selected" : "Select"}
                    </Button>
                  </div>
                ))
              )}
            </div>
          </div>

          <SheetFooter className="mt-4">
            <div className="w-full flex items-center justify-between gap-2">
              <Button variant="ghost" onClick={() => setSelectedIds(new Set())}>Clear</Button>
              <div className="flex items-center gap-2">
                <Button variant="outline" onClick={() => setIsOpen(false)}>Cancel</Button>
                <Button onClick={handleAttach} disabled={selectedIds.size === 0}>Attach Selected</Button>
              </div>
            </div>
          </SheetFooter>
        </SheetContent>
      </Sheet>
    </EvidenceDrawerContext.Provider>
  );
};

// Host component to be mounted once near the app root via the Provider above.
export const EvidenceDrawerHost: React.FC = () => null;
