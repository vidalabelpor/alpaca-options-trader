"use client";

import { Sparkles } from "lucide-react";
import type { Pin } from "@/lib/data/types";

export function PinGrid({ pins }: { pins: Pin[] }) {
  if (pins.length === 0) {
    return (
      <div className="text-center py-20 border border-dashed border-[var(--border)] rounded-2xl">
        <Sparkles className="h-6 w-6 mx-auto text-[var(--muted-foreground)] mb-3" />
        <p className="text-[var(--muted-foreground)]">
          Drop your first pin to start building your vision.
        </p>
      </div>
    );
  }
  return (
    <div className="columns-2 md:columns-3 lg:columns-4 gap-4 [column-fill:_balance]">
      {pins.map((p) => (
        <div
          key={p.id}
          className="mb-4 break-inside-avoid rounded-2xl overflow-hidden border border-[var(--border)] bg-[var(--card)] group relative"
        >
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={p.imageUrl}
            alt={p.caption ?? p.category}
            className="w-full block"
            loading="lazy"
          />
          <div className="absolute top-2 left-2 text-[10px] uppercase tracking-wider bg-black/50 text-white rounded-full px-2 py-0.5">
            {p.category}
            {p.generated ? " · ai" : ""}
          </div>
          {p.caption && (
            <div className="p-3 text-xs text-[var(--muted-foreground)]">
              {p.caption}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
