"use client";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ReferenceLine,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import type { DayEntry } from "@/lib/types";

interface Props {
  data: DayEntry[];
  dailyLimitUsd: number;
}

export function CostChart({ data, dailyLimitUsd }: Props) {
  return (
    <div className="rounded-xl border border-border bg-card p-5">
      <h3 className="text-sm font-semibold mb-4">Daily Cost (USD) — Last 7 Days</h3>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data} margin={{ top: 4, right: 8, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
          <XAxis
            dataKey="date"
            tick={{ fontSize: 11 }}
            tickFormatter={(v: string) => v.slice(5)}
          />
          <YAxis tick={{ fontSize: 11 }} tickFormatter={(v: number) => `$${v.toFixed(2)}`} />
          <Tooltip
            formatter={(v) => [`$${Number(v ?? 0).toFixed(4)}`, "Cost"]}

            labelStyle={{ fontSize: 12 }}
            contentStyle={{ fontSize: 12 }}
          />
          <ReferenceLine
            y={dailyLimitUsd}
            stroke="#ef4444"
            strokeDasharray="6 3"
            label={{ value: "Daily limit", position: "insideTopRight", fontSize: 10, fill: "#ef4444" }}
          />
          <Bar dataKey="cost_usd" fill="var(--primary)" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
