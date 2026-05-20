"use client";

import { useCallback, useState } from "react";
import { api } from "@/lib/api";
import type { Message, Session } from "@/lib/types";

interface UseChatReturn {
  messages: Message[];
  sessionId: string | null;
  isLoading: boolean;
  error: string | null;
  sendMessage: (text: string) => Promise<void>;
  loadSession: (session: Session) => Promise<void>;
  startNewChat: () => void;
}

export function useChat(): UseChatReturn {
  const [messages, setMessages] = useState<Message[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const sendMessage = useCallback(
    async (text: string) => {
      setError(null);
      const userMsg: Message = { role: "human", content: text };
      setMessages((prev) => [...prev, userMsg]);
      setIsLoading(true);

      try {
        const res = await api.sendMessage(sessionId, text);
        setSessionId(res.session_id);
        const aiMsg: Message = {
          role: "ai",
          content: res.answer,
          sources: res.sources,
          estimated_cost_usd: res.estimated_cost_usd,
          retrieval_ms: res.retrieval_ms,
          rerank_ms: res.rerank_ms,
          generation_ms: res.generation_ms,
          total_ms: res.total_ms,
        };
        setMessages((prev) => [...prev, aiMsg]);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Something went wrong");
        setMessages((prev) => prev.slice(0, -1)); // remove optimistic user message
      } finally {
        setIsLoading(false);
      }
    },
    [sessionId]
  );

  const loadSession = useCallback(async (session: Session) => {
    setError(null);
    setSessionId(session.id);
    const history = await api.getHistory(session.id);
    setMessages(history);
  }, []);

  const startNewChat = useCallback(() => {
    setMessages([]);
    setSessionId(null);
    setError(null);
  }, []);

  return { messages, sessionId, isLoading, error, sendMessage, loadSession, startNewChat };
}
