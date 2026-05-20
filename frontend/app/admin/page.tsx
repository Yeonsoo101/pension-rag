"use client";

import Link from "next/link";
import { useMetrics } from "@/hooks/useMetrics";
import { CostChart } from "@/components/admin/CostChart";
import { LatencyChart } from "@/components/admin/LatencyChart";
import { ErrorRateCard } from "@/components/admin/ErrorRateCard";
import { ArrowLeft, RefreshCw } from "lucide-react";

export default function AdminPage() {
  const { metrics, error } = useMetrics(30_000);

  return (
    <div className="min-h-screen bg-background px-6 py-8 max-w-5xl mx-auto">
      <div className="flex items-center justify-between mb-8">
        <div className="flex items-center gap-3">
          <Link
            href="/chat"
            className="flex items-center gap-1.5 text-sm text-muted-foreground hover:text-foreground transition-colors"
          >
            <ArrowLeft size={14} />
            Back to chat
          </Link>
          <span className="text-muted-foreground">/</span>
          <h1 className="text-sm font-semibold">Admin Dashboard</h1>
        </div>
        <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
          <RefreshCw size={11} />
          Auto-refreshes every 30s
        </div>
      </div>

      {error && (
        <div className="mb-6 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          Could not load metrics: {error}
        </div>
      )}

      {!metrics && !error && (
        <div className="text-sm text-muted-foreground">Loading metrics...</div>
      )}

      {metrics && (
        <div className="space-y-6">
          <ErrorRateCard
            today={metrics.today}
            circuitBreakerStatus={metrics.circuit_breaker_status}
          />

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <CostChart data={metrics.last_7_days} dailyLimitUsd={5} />
            <LatencyChart breakdown={metrics.latency_breakdown} />
          </div>
        </div>
      )}
    </div>
  );
}
