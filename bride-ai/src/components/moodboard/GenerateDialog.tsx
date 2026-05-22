"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Wand2, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { Label, Textarea } from "@/components/ui/input";
import type { Pin } from "@/lib/data/types";
import { cn } from "@/lib/utils";

const CATEGORIES = [
  "dress",
  "venue",
  "florals",
  "table",
  "paper",
  "beauty",
  "other",
] as const;

export function GenerateDialog({ pins }: { pins: Pin[] }) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [selected, setSelected] = useState<string[]>([]);
  const [prompt, setPrompt] = useState("");
  const [category, setCategory] = useState<(typeof CATEGORIES)[number]>("dress");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const toggle = (id: string) => {
    setSelected((s) =>
      s.includes(id) ? s.filter((x) => x !== id) : s.length >= 4 ? s : [...s, id],
    );
  };

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      const res = await fetch("/api/image/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ prompt, pinIds: selected, category }),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `HTTP ${res.status}`);
      }
      setOpen(false);
      setPrompt("");
      setSelected([]);
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <Button variant="outline" onClick={() => setOpen(true)}>
        <Wand2 className="h-4 w-4" /> Generate a vision
      </Button>
      <Dialog
        open={open}
        onOpenChange={setOpen}
        className="max-w-2xl"
      >
        <DialogTitle>Render your dream</DialogTitle>
        <DialogDescription>
          Pick up to 4 reference pins, describe what you want, and we&apos;ll
          render it with Nano Banana.
        </DialogDescription>
        <div className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label>Reference pins ({selected.length}/4)</Label>
            {pins.length === 0 ? (
              <p className="text-sm text-[var(--muted-foreground)]">
                Save a few inspiration pins first.
              </p>
            ) : (
              <div className="grid grid-cols-4 gap-2 max-h-48 overflow-y-auto">
                {pins.slice(0, 24).map((p) => (
                  <button
                    type="button"
                    key={p.id}
                    onClick={() => toggle(p.id)}
                    className={cn(
                      "relative aspect-square rounded-lg overflow-hidden border-2 transition",
                      selected.includes(p.id)
                        ? "border-[var(--primary)]"
                        : "border-transparent opacity-70 hover:opacity-100",
                    )}
                  >
                    {/* eslint-disable-next-line @next/next/no-img-element */}
                    <img src={p.imageUrl} alt="" className="w-full h-full object-cover" />
                  </button>
                ))}
              </div>
            )}
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="cat">Render category</Label>
            <select
              id="cat"
              value={category}
              onChange={(e) => setCategory(e.target.value as typeof category)}
              className="h-10 w-full rounded-xl border border-[var(--border)] bg-white px-3 text-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--ring)] capitalize"
            >
              {CATEGORIES.map((c) => (
                <option key={c} value={c} className="capitalize">
                  {c}
                </option>
              ))}
            </select>
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="prompt">Brief</Label>
            <Textarea
              id="prompt"
              rows={3}
              value={prompt}
              onChange={(e) => setPrompt(e.target.value)}
              placeholder="A flowy chiffon A-line dress, off-shoulder, ivory, coastal vibe…"
            />
          </div>
          {error && (
            <div className="text-sm text-[var(--destructive)]">{error}</div>
          )}
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="ghost" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button onClick={submit} disabled={busy || !prompt.trim()}>
              {busy && <Loader2 className="h-4 w-4 animate-spin" />}
              Render
            </Button>
          </div>
        </div>
      </Dialog>
    </>
  );
}
