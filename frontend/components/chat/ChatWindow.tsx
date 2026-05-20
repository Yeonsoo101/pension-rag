"use client";

import { useEffect, useRef } from "react";
import type { Message } from "@/lib/types";
import { MessageBubble } from "./MessageBubble";
import { Loader2 } from "lucide-react";

interface Props {
  messages: Message[];
  isLoading: boolean;
  error: string | null;
}

export function ChatWindow({ messages, isLoading, error }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  return (
    <div className="flex-1 overflow-y-auto px-4 py-4">
      {messages.length === 0 && !isLoading && (
        <div className="flex h-full flex-col items-center justify-center gap-2 text-center text-muted-foreground">
          <p className="text-2xl font-semibold text-foreground">Pension Assistant</p>
          <p className="text-sm max-w-sm">
            Ask me anything about your Aviva workplace pension, state pension, tax relief, or
            annual allowances.
          </p>
        </div>
      )}

      {messages.map((msg, i) => (
        <MessageBubble key={i} message={msg} />
      ))}

      {isLoading && (
        <div className="flex items-center gap-2 text-muted-foreground text-sm py-3">
          <Loader2 size={14} className="animate-spin" />
          <span>Searching documents and generating answer...</span>
        </div>
      )}

      {error && (
        <div className="my-3 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
