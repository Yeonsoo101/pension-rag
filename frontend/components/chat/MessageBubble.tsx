"use client";

import type { Message } from "@/lib/types";
import { SourcesPanel } from "./SourcesPanel";
import { cn } from "@/lib/utils";

interface Props {
  message: Message;
}

export function MessageBubble({ message }: Props) {
  const isHuman = message.role === "human";

  return (
    <div className={cn("flex flex-col gap-1 my-3", isHuman ? "items-end" : "items-start")}>
      <div
        className={cn(
          "max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed whitespace-pre-wrap",
          isHuman
            ? "bg-primary text-primary-foreground rounded-br-sm"
            : "bg-muted text-foreground rounded-bl-sm border border-border"
        )}
      >
        {message.content}
      </div>

      {!isHuman && message.sources && message.sources.length > 0 && (
        <SourcesPanel sources={message.sources} />
      )}

      {!isHuman && message.total_ms !== undefined && (
        <div className="text-xs text-muted-foreground px-1 flex gap-3">
          <span>Retrieval {message.retrieval_ms}ms</span>
          <span>Rerank {message.rerank_ms}ms</span>
          <span>Generate {message.generation_ms}ms</span>
          <span className="font-medium">${message.estimated_cost_usd?.toFixed(4)}</span>
        </div>
      )}
    </div>
  );
}
