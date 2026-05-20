import type { ChatResponse, Message, Metrics, Session } from "./types";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

async function fetchJSON<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body?.detail?.error ?? `HTTP ${res.status}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  sendMessage: (sessionId: string | null, message: string) =>
    fetchJSON<ChatResponse>("/chat", {
      method: "POST",
      body: JSON.stringify({ session_id: sessionId, message }),
    }),

  listSessions: () => fetchJSON<Session[]>("/sessions"),

  getHistory: (sessionId: string) =>
    fetchJSON<Message[]>(`/sessions/${sessionId}/history`),

  getMetrics: () => fetchJSON<Metrics>("/metrics"),

  health: () => fetchJSON<{ status: string }>("/health"),
};
