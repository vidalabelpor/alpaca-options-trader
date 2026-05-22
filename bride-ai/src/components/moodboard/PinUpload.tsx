"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Plus, Loader2, Upload, Link as LinkIcon } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogTitle, DialogDescription } from "@/components/ui/dialog";
import { Input, Label, Textarea } from "@/components/ui/input";

const CATEGORIES = [
  "dress",
  "venue",
  "florals",
  "table",
  "paper",
  "beauty",
  "other",
] as const;

export function PinUpload() {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState<"url" | "file">("url");
  const [url, setUrl] = useState("");
  const [category, setCategory] = useState<(typeof CATEGORIES)[number]>("dress");
  const [caption, setCaption] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const reset = () => {
    setUrl("");
    setCaption("");
    setFile(null);
    setError(null);
  };

  const submit = async () => {
    setSubmitting(true);
    setError(null);
    try {
      let dataUrl: string | undefined;
      if (mode === "file" && file) {
        dataUrl = await new Promise<string>((resolve, reject) => {
          const r = new FileReader();
          r.onload = () => resolve(String(r.result));
          r.onerror = () => reject(r.error);
          r.readAsDataURL(file);
        });
      }
      const res = await fetch("/api/pins", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          url: mode === "url" ? url : undefined,
          dataUrl,
          category,
          caption: caption || undefined,
        }),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `HTTP ${res.status}`);
      }
      setOpen(false);
      reset();
      router.refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <Button onClick={() => setOpen(true)}>
        <Plus className="h-4 w-4" /> Add inspiration
      </Button>
      <Dialog open={open} onOpenChange={(v) => { setOpen(v); if (!v) reset(); }}>
        <DialogTitle>Add inspiration</DialogTitle>
        <DialogDescription>
          Paste a Pinterest / Instagram image URL, or upload a screenshot.
        </DialogDescription>
        <div className="flex gap-2 mb-4">
          <button
            type="button"
            className={`flex-1 flex items-center justify-center gap-2 rounded-xl border px-3 py-2 text-sm ${mode === "url" ? "border-[var(--primary)] bg-[var(--muted)]" : "border-[var(--border)]"}`}
            onClick={() => setMode("url")}
          >
            <LinkIcon className="h-4 w-4" /> URL
          </button>
          <button
            type="button"
            className={`flex-1 flex items-center justify-center gap-2 rounded-xl border px-3 py-2 text-sm ${mode === "file" ? "border-[var(--primary)] bg-[var(--muted)]" : "border-[var(--border)]"}`}
            onClick={() => setMode("file")}
          >
            <Upload className="h-4 w-4" /> Upload
          </button>
        </div>
        <div className="flex flex-col gap-4">
          {mode === "url" ? (
            <div className="flex flex-col gap-2">
              <Label htmlFor="url">Image or pin URL</Label>
              <Input
                id="url"
                value={url}
                onChange={(e) => setUrl(e.target.value)}
                placeholder="https://www.pinterest.com/pin/..."
              />
            </div>
          ) : (
            <div className="flex flex-col gap-2">
              <Label htmlFor="file">Image file</Label>
              <Input
                id="file"
                type="file"
                accept="image/*"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              />
            </div>
          )}
          <div className="flex flex-col gap-2">
            <Label htmlFor="cat">Category</Label>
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
            <Label htmlFor="caption">Caption (optional)</Label>
            <Textarea
              id="caption"
              rows={2}
              value={caption}
              onChange={(e) => setCaption(e.target.value)}
              placeholder="What about this pin made you save it?"
            />
          </div>
          {error && (
            <div className="text-sm text-[var(--destructive)]">{error}</div>
          )}
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="ghost" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button
              onClick={submit}
              disabled={submitting || (mode === "url" ? !url : !file)}
            >
              {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
              Save
            </Button>
          </div>
        </div>
      </Dialog>
    </>
  );
}
