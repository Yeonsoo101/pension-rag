export interface Source {
  source: string;
  section: string;
}

export interface Message {
  id?: number;
  role: "human" | "ai";
  content: string;
  created_at?: string;
  // Only present on AI messages in the current request
  sources?: Source[];
  estimated_cost_usd?: number;
  retrieval_ms?: number;
  rerank_ms?: number;
  generation_ms?: number;
  total_ms?: number;
}

export interface Session {
  id: string;
  title: string;
  created_at: string;
  last_active: string;
}

export interface ChatResponse {
  session_id: string;
  answer: string;
  sources: Source[];
  prompt_tokens: number;
  completion_tokens: number;
  estimated_cost_usd: number;
  retrieval_ms: number;
  rerank_ms: number;
  generation_ms: number;
  total_ms: number;
}

export interface DailyStats {
  total_requests: number;
  total_cost_usd: number;
  avg_latency_ms: number;
  error_count: number;
  error_rate: number;
}

export interface DayEntry {
  date: string;
  requests: number;
  cost_usd: number;
  errors: number;
}

export interface LatencyBreakdown {
  avg_retrieval_ms: number;
  avg_rerank_ms: number;
  avg_generation_ms: number;
}

export interface Metrics {
  today: DailyStats;
  last_7_days: DayEntry[];
  latency_breakdown: LatencyBreakdown;
  circuit_breaker_status: string;
}
