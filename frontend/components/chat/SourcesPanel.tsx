"use client";

import { useState } from "react";
import type { Source } from "@/lib/types";
import { ChevronDown, ChevronRight, FileText } from "lucide-react";

interface Props {
  sources: Source[];
}

export function SourcesPanel({ sources }: Props) {
  const [open, setOpen] = useState(false);

  return (
    <div className="max-w-[80%] text-xs">
      <button
        onClick={() => setOpen((v) => !v)}
        className="flex items-center gap-1 text-muted-foreground hover:text-foreground transition-colors px-1"
      >
        {open ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
        {sources.length} source{sources.length !== 1 ? "s" : ""}
      </button>

      {open && (
        <ul className="mt-1 space-y-1 pl-4 border-l border-border">
          {sources.map((s, i) => (
            <li key={i} className="flex items-start gap-1.5 text-muted-foreground">
              <FileText size={10} className="mt-0.5 shrink-0" />
              <span>
                <span className="font-medium text-foreground">{s.source}</span>
                {s.section && s.section !== "N/A" && (
                  <span className="text-muted-foreground"> — {s.section}</span>
                )}
              </span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
