"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Loader2, Sparkles } from "lucide-react";
import { Button } from "@/components/ui/button";
import { VendorCard, DeckActionButtons, type Decision } from "./VendorCard";
import type { Vendor, VendorCategory } from "@/lib/data/types";
import { VENDOR_CATEGORIES, VENDOR_CATEGORY_LABELS } from "@/lib/data/types";
import { cn } from "@/lib/utils";

type Scored = { vendor: Vendor; score: number; reason: string };

export function SwipeDeck() {
  const [category, setCategory] = useState<VendorCategory | "all">("all");
  const [queue, setQueue] = useState<Scored[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchQueue = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs =
        category === "all" ? "" : `?category=${encodeURIComponent(category)}`;
      const res = await fetch(`/api/vendors/queue${qs}`);
      if (!res.ok) throw new Error(await res.text());
      const data = (await res.json()) as { items: Scored[] };
      setQueue(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }, [category]);

  useEffect(() => {
    const ctrl = new AbortController();
    (async () => {
      // Defer setLoading off the synchronous effect body to satisfy
      // react-hooks/set-state-in-effect — this fetch is a subscription
      // to an external source (the API), keyed by `category`.
      await Promise.resolve();
      if (ctrl.signal.aborted) return;
      setLoading(true);
      try {
        const qs =
          category === "all"
            ? ""
            : `?category=${encodeURIComponent(category)}`;
        const res = await fetch(`/api/vendors/queue${qs}`, {
          signal: ctrl.signal,
        });
        if (!res.ok) throw new Error(await res.text());
        const data = (await res.json()) as { items: Scored[] };
        if (ctrl.signal.aborted) return;
        setQueue(data.items);
        setError(null);
      } catch (err) {
        if (ctrl.signal.aborted) return;
        setError(err instanceof Error ? err.message : String(err));
      } finally {
        if (!ctrl.signal.aborted) setLoading(false);
      }
    })();
    return () => ctrl.abort();
  }, [category]);

  const top = queue[0];
  const next = queue[1];

  const recordSwipe = useCallback(
    async (decision: Decision) => {
      if (!top) return;
      const remaining = queue.slice(1);
      setQueue(remaining);
      try {
        await fetch("/api/vendors/swipe", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            vendorId: top.vendor.id,
            decision,
            matchScore: top.score,
            reason: top.reason,
          }),
        });
      } catch {
        // ignore network errors; user already swiped
      }
      if (remaining.length === 0) {
        void fetchQueue();
      }
    },
    [top, queue, fetchQueue],
  );

  const categories = useMemo(
    () => ["all", ...VENDOR_CATEGORIES] as const,
    [],
  );

  return (
    <div className="flex flex-col items-center">
      <div className="w-full max-w-md mb-4 flex gap-2 overflow-x-auto pb-1">
        {categories.map((c) => (
          <button
            key={c}
            onClick={() => setCategory(c as VendorCategory | "all")}
            className={cn(
              "shrink-0 rounded-full px-3 py-1 text-xs uppercase tracking-wider border transition",
              c === category
                ? "bg-[var(--primary)] text-[var(--primary-foreground)] border-[var(--primary)]"
                : "bg-transparent border-[var(--border)] text-[var(--muted-foreground)] hover:bg-[var(--muted)]",
            )}
          >
            {c === "all" ? "All" : VENDOR_CATEGORY_LABELS[c as VendorCategory]}
          </button>
        ))}
      </div>

      <div className="relative w-full max-w-md aspect-[3/4]">
        {loading && queue.length === 0 ? (
          <div className="absolute inset-0 flex items-center justify-center text-[var(--muted-foreground)]">
            <Loader2 className="h-5 w-5 animate-spin mr-2" /> Finding your vibe…
          </div>
        ) : error ? (
          <div className="absolute inset-0 flex items-center justify-center text-[var(--destructive)] text-sm p-6 text-center">
            {error}
          </div>
        ) : queue.length === 0 ? (
          <div className="absolute inset-0 flex flex-col items-center justify-center text-center px-6">
            <Sparkles className="h-6 w-6 text-[var(--primary)] mb-3" />
            <p className="font-serif text-2xl mb-2">You&apos;ve seen them all.</p>
            <p className="text-[var(--muted-foreground)] text-sm mb-4">
              Try another category, or check your shortlist.
            </p>
            <Button onClick={() => void fetchQueue()}>Refresh</Button>
          </div>
        ) : (
          <>
            {next && (
              <VendorCard
                key={next.vendor.id}
                vendor={next.vendor}
                score={next.score}
                reason={next.reason}
                onDecision={() => {}}
                isTop={false}
              />
            )}
            {top && (
              <VendorCard
                key={top.vendor.id}
                vendor={top.vendor}
                score={top.score}
                reason={top.reason}
                onDecision={recordSwipe}
                isTop
              />
            )}
          </>
        )}
      </div>

      {queue.length > 0 && (
        <DeckActionButtons onDecision={recordSwipe} disabled={loading} />
      )}
    </div>
  );
}
