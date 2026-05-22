"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Check, Plus, Loader2 } from "lucide-react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";
import { Dialog, DialogTitle } from "@/components/ui/dialog";
import { cn } from "@/lib/utils";
import type { Task } from "@/lib/data/types";

function fmt(iso: string | undefined) {
  if (!iso) return "";
  try {
    return new Date(iso).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  } catch {
    return "";
  }
}

export function TimelineList({ tasks }: { tasks: Task[] }) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [due, setDue] = useState("");
  const [busy, setBusy] = useState(false);

  const sorted = [...tasks].sort((a, b) => {
    if (a.done !== b.done) return a.done ? 1 : -1;
    return (a.dueDate ?? "").localeCompare(b.dueDate ?? "");
  });

  const toggle = async (t: Task) => {
    await fetch("/api/tasks", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id: t.id, done: !t.done }),
    });
    router.refresh();
  };

  const add = async () => {
    setBusy(true);
    try {
      await fetch("/api/tasks", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title,
          dueDate: due ? new Date(due).toISOString() : undefined,
        }),
      });
      setOpen(false);
      setTitle("");
      setDue("");
      router.refresh();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <div className="flex justify-end">
        <Button onClick={() => setOpen(true)}>
          <Plus className="h-4 w-4" /> Add task
        </Button>
      </div>
      <Card>
        <div className="divide-y divide-[var(--border)]">
          {sorted.map((t) => (
            <button
              key={t.id}
              onClick={() => toggle(t)}
              className="w-full text-left flex items-center gap-4 px-5 py-3 hover:bg-[var(--muted)] transition"
            >
              <span
                className={cn(
                  "h-5 w-5 rounded-full border flex items-center justify-center shrink-0",
                  t.done
                    ? "bg-[var(--primary)] border-[var(--primary)]"
                    : "border-[var(--border)]",
                )}
              >
                {t.done && <Check className="h-3 w-3 text-white" />}
              </span>
              <div className="flex-1 min-w-0">
                <div
                  className={cn(
                    "text-sm",
                    t.done && "line-through text-[var(--muted-foreground)]",
                  )}
                >
                  {t.title}
                </div>
                {t.dueDate && (
                  <div className="text-xs text-[var(--muted-foreground)]">
                    Due {fmt(t.dueDate)}
                    {t.monthsBefore != null && ` · ${t.monthsBefore} mo out`}
                  </div>
                )}
              </div>
            </button>
          ))}
        </div>
      </Card>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogTitle>Add task</DialogTitle>
        <div className="flex flex-col gap-3">
          <div className="flex flex-col gap-1">
            <Label htmlFor="t">Title</Label>
            <Input id="t" value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>
          <div className="flex flex-col gap-1">
            <Label htmlFor="d">Due date</Label>
            <Input id="d" type="date" value={due} onChange={(e) => setDue(e.target.value)} />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="ghost" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button onClick={add} disabled={!title || busy}>
              {busy && <Loader2 className="h-4 w-4 animate-spin" />}
              Save
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
