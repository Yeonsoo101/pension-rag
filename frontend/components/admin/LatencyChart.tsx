"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import type { LatencyBreakdown } from "@/lib/types";

interface Props {
  breakdown: LatencyBreakdown;
}

export function LatencyChart({ breakdown }: Props) {
  const data = [
    {
      stage: "Average",
      Retrieval: breakdown.avg_retrieval_ms,
      Rerank: breakdown.avg_rerank_ms,
      Generation: breakdown.avg_generation_ms,
    },
  ];

  const total =
    breakdown.avg_retrieval_ms + breakdown.avg_rerank_ms + breakdown.avg_generation_ms;

  return (
    <div className="rounded-xl border border-border bg-card p-5">
      <h3 className="text-sm font-semibold mb-1">Pipeline Latency Breakdown</h3>
      <p className="text-xs text-muted-foreground mb-4">
        Average total: <span className="font-medium text-foreground">{total.toFixed(0)}ms</span>
      </p>
      <ResponsiveContainer width="100%" height={180}>
        <BarChart data={data} layout="vertical" margin={{ top: 0, right: 16, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" horizontal={false} />
          <XAxis
            type="number"
            tick={{ fontSize: 11 }}
            tickFormatter={(v: number) => `${v}ms`}
          />
          <YAxis type="category" dataKey="stage" tick={{ fontSize: 11 }} width={60} />
          <Tooltip
            formatter={(v) => [`${Number(v ?? 0).toFixed(0)}ms`]}
            contentStyle={{ fontSize: 12 }}
          />
          <Legend iconSize={10} wrapperStyle={{ fontSize: 12 }} />
          <Bar dataKey="Retrieval" stackId="a" fill="#6366f1" radius={0} />
          <Bar dataKey="Rerank" stackId="a" fill="#f59e0b" radius={0} />
          <Bar dataKey="Generation" stackId="a" fill="#10b981" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
