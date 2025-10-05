"use client";

import React from "react";
import { useParams } from "next/navigation";
import { useRecentScans } from "@/hooks/useApi";
import { useScanContext } from "@/app/[projectId]/dcs-acs/ScanContext";
import type { RecentScanItem } from "@/lib/api";

export function ScanSwitcher() {
  const params = useParams();
  const projectIdStr = (params?.projectId as string) || "";
  const projectId = Number(projectIdStr);
  const { data } = useRecentScans(projectId || 0);
  const { activeScanId, setScanId } = useScanContext();

  const scans: RecentScanItem[] = Array.isArray(data?.scans) ? (data!.scans as RecentScanItem[]) : [];

  return (
    <div className="flex items-center gap-2">
      <label className="text-xs text-muted-foreground" htmlFor="scan-switcher">Scan</label>
      <select
        id="scan-switcher"
        className="h-8 rounded-md border bg-background px-2 text-sm"
        value={activeScanId || "LATEST"}
        onChange={(e) => {
          const v = e.target.value;
          if (v === "LATEST") setScanId(undefined);
          else setScanId(v);
        }}
        aria-label="Select scan context"
      >
        <option value="LATEST">Latest</option>
        {scans.slice(0, 20).map((s: RecentScanItem, idx: number) => {
          const id = String(s.scan_id ?? idx);
          const created = s.created_at ? new Date(s.created_at).toLocaleString() : "";
          const shortId = id.slice(0, 8);
          return (
            <option key={`${id}-${idx}`} value={id}>{`${created} • ${shortId}`}</option>
          );
        })}
      </select>
    </div>
  );
}
