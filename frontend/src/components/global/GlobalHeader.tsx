"use client";

import React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Bell, Search, ChevronDown, Coins } from "lucide-react";
import { useCreditBalance } from "@/hooks/useApi";

// Minimal, non-intrusive global header that sits at the top across pages.
// Shows: project quick-nav, search, credits, notifications.
// Project selector: links to /projects for now (full selector can be added later).

export default function GlobalHeader() {
  // const pathname = usePathname();
  const router = useRouter();
  const { data: creditBalance } = useCreditBalance();

  return (
    <header className="sticky top-0 z-40 w-full border-b border-white/10 backdrop-blur supports-[backdrop-filter]:bg-background/60">
      <div className="mx-auto max-w-screen-2xl px-4 py-2">
        <div className="flex items-center gap-3">
          {/* Brand */}
          <Link href="/" className="shrink-0 font-semibold tracking-tight">
            SEO Toolkit
          </Link>

          {/* Project Selector (placeholder -> /projects) */}
          <Button
            variant="outline"
            size="sm"
            className="hidden sm:inline-flex"
            onClick={() => router.push("/projects")}
          >
            Project
            <ChevronDown size={14} className="ml-1" />
          </Button>

          {/* Global Search */}
          <div className="relative flex-1 max-w-xl ml-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground" />
            <Input
              placeholder="Search across app (pages, issues, assets, reports)"
              className="pl-10"
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  const q = (e.target as HTMLInputElement).value.trim();
                  if (q) router.push(`/search?q=${encodeURIComponent(q)}`);
                }
              }}
            />
          </div>

          {/* Credits */}
          <div className="hidden md:flex items-center gap-1 px-2 py-1 rounded-md border border-yellow-500/30 bg-yellow-500/10">
            <Coins className="h-4 w-4 text-yellow-400" />
            <span className="text-xs text-yellow-300 font-medium">
              {((creditBalance as any)?.total_credits ?? (creditBalance as any)?.balance ?? (creditBalance as any)?.available ?? 0)} cr
            </span>
          </div>

          {/* Notifications */}
          <Button variant="ghost" size="icon" className="relative">
            <Bell className="h-5 w-5" />
            {/* Dot */}
            <span className="absolute right-1 top-1 h-2 w-2 rounded-full bg-red-500" />
          </Button>
        </div>
      </div>
    </header>
  );
}
