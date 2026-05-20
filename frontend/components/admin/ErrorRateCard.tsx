"use client";

import type { DailyStats } from "@/lib/types";
import { cn } from "@/lib/utils";
import { ShieldCheck, ShieldAlert } from "lucide-react";

interface Props {
  today: DailyStats;
  circuitBreakerStatus: string;
}

function StatCell({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col gap-0.5">
      <span className="text-xs text-muted-foreground">{label}</span>
      <span className="text-lg font-semibold">{value}</span>
    </div>
  );
}

export function ErrorRateCard({ today, circuitBreakerStatus }: Props) {
  const isOpen = circuitBreakerStatus === "OPEN";
  const isHalfOpen = circuitBreakerStatus === "HALF_OPEN";

  return (
    <div className="rounded-xl border border-border bg-card p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold">Today&apos;s Health</h3>
        <span
          className={cn(
            "flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium",
            isOpen
              ? "bg-red-100 text-red-700"
              : isHalfOpen
              ? "bg-yellow-100 text-yellow-700"
              : "bg-green-100 text-green-700"
          )}
        >
          {isOpen ? (
            <ShieldAlert size={12} />
          ) : (
            <ShieldCheck size={12} />
          )}
          Circuit breaker: {circuitBreakerStatus}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <StatCell label="Requests" value={String(today.total_requests)} />
        <StatCell label="Cost" value={`$${today.total_cost_usd.toFixed(4)}`} />
        <StatCell label="Avg latency" value={`${today.avg_latency_ms.toFixed(0)}ms`} />
        <StatCell
          label="Error rate"
          value={`${(today.error_rate * 100).toFixed(1)}%`}
        />
      </div>

      {today.error_count > 0 && (
        <p className="text-xs text-red-600">
          {today.error_count} error{today.error_count !== 1 ? "s" : ""} today
        </p>
      )}
    </div>
  );
}
