"use client";

import { useEffect, useState } from "react";
import type { Session } from "@/lib/types";
import { api } from "@/lib/api";
import { PlusCircle, MessageSquare, BarChart2 } from "lucide-react";
import { cn } from "@/lib/utils";
import Link from "next/link";

interface Props {
  activeSessionId: string | null;
  onSelectSession: (session: Session) => void;
  onNewChat: () => void;
}

export function SessionSidebar({ activeSessionId, onSelectSession, onNewChat }: Props) {
  const [sessions, setSessions] = useState<Session[]>([]);

  useEffect(() => {
    api.listSessions().then(setSessions).catch(() => {});
    const interval = setInterval(() => {
      api.listSessions().then(setSessions).catch(() => {});
    }, 10_000);
    return () => clearInterval(interval);
  }, []);

  return (
    <aside className="flex h-full w-64 flex-col border-r border-border bg-secondary/30">
      <div className="p-4 border-b border-border">
        <p className="text-sm font-semibold text-foreground mb-3">Pension Assistant</p>
        <button
          onClick={onNewChat}
          className="flex w-full items-center gap-2 rounded-lg border border-border bg-background px-3 py-2 text-sm hover:bg-muted transition-colors"
        >
          <PlusCircle size={14} />
          New chat
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto p-2 space-y-0.5">
        {sessions.length === 0 && (
          <p className="px-2 py-3 text-xs text-muted-foreground">No conversations yet</p>
        )}
        {sessions.map((s) => (
          <button
            key={s.id}
            onClick={() => onSelectSession(s)}
            className={cn(
              "flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-left transition-colors",
              s.id === activeSessionId
                ? "bg-primary text-primary-foreground"
                : "hover:bg-muted text-foreground"
            )}
          >
            <MessageSquare size={13} className="shrink-0" />
            <span className="truncate">{s.title}</span>
          </button>
        ))}
      </nav>

      <div className="p-3 border-t border-border">
        <Link
          href="/admin"
          className="flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
        >
          <BarChart2 size={14} />
          Admin dashboard
        </Link>
      </div>
    </aside>
  );
}
