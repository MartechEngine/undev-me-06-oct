"use client";

import React from 'react';
import { useCreditLedger } from '@/hooks/useApi';

export default function CreditMiniLedger() {
  const { data: entries, isLoading } = useCreditLedger(0, 5);
  return (
    <div className="space-y-2 text-sm min-h-[84px]">
      {isLoading && <div className="text-muted-foreground">Loading…</div>}
      {!isLoading && (!entries || entries.length === 0) && (
        <div className="text-muted-foreground">No recent transactions</div>
      )}
      {!isLoading && entries && entries.slice(0, 5).map((e) => {
        const amt = e.amount;
        const sign = amt >= 0 ? '+' : '';
        const color = amt >= 0 ? 'text-emerald-400' : 'text-red-400';
        return (
          <div key={String(e.id)} className="flex items-center justify-between">
            <span className="truncate pr-2">{e.description || e.transaction_type}</span>
            <span className={color}>{sign}{amt}</span>
          </div>
        );
      })}
    </div>
  );
}
