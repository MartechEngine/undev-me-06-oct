"use client";

import React, { useState, useEffect } from "react";
import { Dialog, DialogContent, DialogTitle } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Command } from "lucide-react";
import { cn } from "@/lib/utils";

interface CommandBarProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

export const CommandBar: React.FC<CommandBarProps> = ({ open, onOpenChange }) => {
  const [query, setQuery] = useState("");

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "k" && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        onOpenChange(!open);
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [open, onOpenChange]);

  const suggestions = [
    "Navigate to Rank Tracker",
    "Draft a blog post about SEO trends",
    "Analyze competitor keywords",
    "Generate content strategy",
    "Run technical audit",
    "Check backlink opportunities"
  ];

  const filteredSuggestions = suggestions.filter(suggestion =>
    suggestion.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[600px] p-0 gap-0">
        {/* Accessible title for screen readers to satisfy Radix a11y */}
        <DialogTitle className="sr-only">Command Bar</DialogTitle>
        <div className="flex items-center border-b px-3 py-3">
          <Command className="mr-2 h-4 w-4 shrink-0 opacity-50" />
          <Input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="What would you like to do? (Ctrl+K)"
            className="border-0 focus-visible:ring-0 focus-visible:ring-offset-0"
            autoFocus
          />
        </div>
        {query && (
          <div className="max-h-[300px] overflow-y-auto p-2">
            {filteredSuggestions.map((suggestion, index) => (
              <div
                key={index}
                className={cn(
                  "px-3 py-2 rounded-md cursor-pointer transition-colors",
                  "hover:bg-muted text-sm"
                )}
                onClick={() => {
                  // Handle command execution
                  onOpenChange(false);
                  setQuery("");
                }}
              >
                {suggestion}
              </div>
            ))}
            {filteredSuggestions.length === 0 && (
              <div className="px-3 py-2 text-sm text-muted-foreground">
                No commands found
              </div>
            )}
          </div>
        )}
      </DialogContent>
    </Dialog>
  );
};