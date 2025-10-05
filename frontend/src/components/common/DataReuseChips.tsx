import React from "react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export type DataChipStatus = "fresh" | "stale" | "expired" | "live";

export type DataChip = {
  id: string;
  label: string;
  ttlMinutes?: number;
  status?: DataChipStatus;
  creditDelta?: number;
  staleSinceMinutes?: number;
  disabled?: boolean;
  onRefresh?: () => void;
  description?: string;
};

function statusClasses(status: DataChipStatus) {
  switch (status) {
    case "fresh":
      return "bg-emerald-500/15 text-emerald-300 border-emerald-500/30";
    case "stale":
      return "bg-amber-500/15 text-amber-300 border-amber-500/30";
    case "expired":
      return "bg-red-500/15 text-red-300 border-red-500/30";
    case "live":
    default:
      return "bg-slate-500/15 text-slate-200 border-slate-500/30";
  }
}

function computeStatus(ttl?: number, provided?: DataChipStatus): DataChipStatus {
  if (provided) return provided;
  if (ttl == null) return "live";
  if (ttl > 60) return "fresh";
  if (ttl > 0) return "stale";
  return "expired";
}

function creditDeltaText(delta?: number) {
  if (typeof delta !== "number" || Number.isNaN(delta)) return null;
  const sign = delta > 0 ? "+" : "";
  return `${sign}${delta.toLocaleString()} credits`;
}

export const DataReuseChips: React.FC<{ items: DataChip[]; compact?: boolean }> = ({ items, compact }) => {
  if (!items.length) return null;

  return (
    <div className={cn("flex flex-wrap gap-2", compact && "gap-1")}
      role="list"
      aria-label="Data reuse chips"
    >
      {items.map((item) => {
        const status = computeStatus(item.ttlMinutes, item.status);
        const deltaText = creditDeltaText(item.creditDelta);
        const ariaDescription = [
          item.description,
          typeof item.ttlMinutes === "number" ? `time to live ${item.ttlMinutes} minutes` : undefined,
          deltaText ? `credit delta ${deltaText}` : undefined,
          status === "stale" && typeof item.staleSinceMinutes === "number" ? `stale for ${item.staleSinceMinutes} minutes` : undefined,
        ]
          .filter(Boolean)
          .join(". ");
        const descriptionId = ariaDescription ? `${item.id}-chip-desc` : undefined;

        return (
          <div
            key={item.id}
            className={cn(
              "flex items-center gap-2 px-2.5 py-1 rounded-full border transition-colors",
              statusClasses(status),
              item.disabled && "opacity-60 cursor-not-allowed"
            )}
            role="listitem"
            aria-live="polite"
            aria-label={`${item.label} status ${status}`}
            aria-describedby={descriptionId}
          >
            <span className="text-xs font-medium">
              {item.label}
              {typeof item.ttlMinutes === "number" && (
                <span className="ml-1 text-[11px] opacity-75">(TTL {item.ttlMinutes}m)</span>
              )}
              {status === "stale" && typeof item.staleSinceMinutes === "number" && (
                <span className="ml-1 text-[11px] opacity-75">stale {item.staleSinceMinutes}m</span>
              )}
              {status === "expired" && (
                <span className="ml-1 text-[11px] opacity-75">expired</span>
              )}
            </span>
            {deltaText && (
              <span className="text-[11px] font-medium opacity-80" aria-hidden="true">
                {deltaText}
              </span>
            )}
            {item.disabled && !item.onRefresh && (
              <span className="text-[11px] opacity-70" aria-hidden="true">
                unavailable
              </span>
            )}
            {item.onRefresh && (
              <Button
                variant="ghost"
                size="sm"
                className="h-6 px-2 text-[11px]"
                onClick={item.onRefresh}
                disabled={item.disabled}
                aria-label={`Refresh ${item.label}`}
              >
                Refresh
              </Button>
            )}
            {ariaDescription && (
              <span id={descriptionId} className="sr-only">
                {ariaDescription}
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
};

export default DataReuseChips;
