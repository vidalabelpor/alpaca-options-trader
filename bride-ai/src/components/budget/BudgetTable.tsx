"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Plus, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Dialog, DialogTitle } from "@/components/ui/dialog";
import { Input, Label } from "@/components/ui/input";
import { formatCurrency } from "@/lib/utils";
import type { BudgetItem } from "@/lib/data/types";

const STATUS: BudgetItem["status"][] = ["planned", "booked", "paid"];

const STATUS_COLORS: Record<BudgetItem["status"], string> = {
  planned: "bg-[var(--muted)] text-[var(--muted-foreground)]",
  booked: "bg-[var(--accent)] text-[var(--accent-foreground)]",
  paid: "bg-[var(--success)] text-white",
};

export function BudgetTable({
  items,
  cap,
}: {
  items: BudgetItem[];
  cap?: number;
}) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({
    category: "",
    vendor: "",
    estimated: "",
    deposit: "",
    status: "planned" as BudgetItem["status"],
  });

  const total = items.reduce((s, i) => s + (i.actual ?? i.estimated ?? 0), 0);
  const deposits = items.reduce((s, i) => s + (i.deposit ?? 0), 0);
  const overCap = cap != null && total > cap;
  const pct = cap ? Math.min(100, Math.round((total / cap) * 100)) : 0;

  const submit = async () => {
    setBusy(true);
    try {
      await fetch("/api/budget", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          category: form.category,
          vendor: form.vendor || undefined,
          estimated: Number(form.estimated || 0),
          deposit: form.deposit ? Number(form.deposit) : undefined,
          status: form.status,
        }),
      });
      setOpen(false);
      setForm({ category: "", vendor: "", estimated: "", deposit: "", status: "planned" });
      router.refresh();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <Card className="p-6">
        <div className="flex items-end justify-between flex-wrap gap-3 mb-3">
          <div>
            <div className="text-xs uppercase tracking-wider text-[var(--muted-foreground)]">
              Spent / planned
            </div>
            <div className="font-serif text-4xl">
              {formatCurrency(total)}{" "}
              {cap != null && (
                <span className="text-[var(--muted-foreground)] text-2xl">
                  / {formatCurrency(cap)}
                </span>
              )}
            </div>
            <div className="text-sm text-[var(--muted-foreground)] mt-1">
              Deposits paid: {formatCurrency(deposits)}
            </div>
          </div>
          <Button onClick={() => setOpen(true)}>
            <Plus className="h-4 w-4" /> Add line item
          </Button>
        </div>
        {cap != null && (
          <div className="w-full h-2 rounded-full bg-[var(--muted)] overflow-hidden">
            <div
              className={`h-full ${overCap ? "bg-[var(--destructive)]" : "bg-[var(--primary)]"}`}
              style={{ width: `${pct}%` }}
            />
          </div>
        )}
        {overCap && (
          <p className="mt-2 text-sm text-[var(--destructive)]">
            Heads up — you&apos;re {formatCurrency(total - (cap ?? 0))} over cap.
          </p>
        )}
      </Card>

      <Card>
        <div className="divide-y divide-[var(--border)]">
          {items.length === 0 ? (
            <div className="p-10 text-center text-[var(--muted-foreground)]">
              No line items yet. Add one, or tell me in chat.
            </div>
          ) : (
            items.map((i) => (
              <div key={i.id} className="grid grid-cols-12 gap-4 px-5 py-4 items-center">
                <div className="col-span-12 md:col-span-4">
                  <div className="font-medium">{i.category}</div>
                  {i.vendor && (
                    <div className="text-sm text-[var(--muted-foreground)]">
                      {i.vendor}
                    </div>
                  )}
                </div>
                <div className="col-span-6 md:col-span-3 text-sm">
                  <div className="text-xs uppercase tracking-wider text-[var(--muted-foreground)]">
                    Estimated
                  </div>
                  <div>{formatCurrency(i.actual ?? i.estimated)}</div>
                </div>
                <div className="col-span-6 md:col-span-3 text-sm">
                  <div className="text-xs uppercase tracking-wider text-[var(--muted-foreground)]">
                    Deposit
                  </div>
                  <div>{i.deposit ? formatCurrency(i.deposit) : "—"}</div>
                </div>
                <div className="col-span-12 md:col-span-2 flex md:justify-end">
                  <span
                    className={`rounded-full text-[10px] uppercase tracking-wider px-2 py-1 ${STATUS_COLORS[i.status]}`}
                  >
                    {i.status}
                  </span>
                </div>
              </div>
            ))
          )}
        </div>
      </Card>

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogTitle>Add line item</DialogTitle>
        <div className="flex flex-col gap-3">
          <div className="grid grid-cols-2 gap-3">
            <div className="flex flex-col gap-1">
              <Label htmlFor="cat">Category</Label>
              <Input
                id="cat"
                value={form.category}
                onChange={(e) => setForm({ ...form, category: e.target.value })}
                placeholder="Photography"
              />
            </div>
            <div className="flex flex-col gap-1">
              <Label htmlFor="ven">Vendor</Label>
              <Input
                id="ven"
                value={form.vendor}
                onChange={(e) => setForm({ ...form, vendor: e.target.value })}
                placeholder="Marin & Co."
              />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="flex flex-col gap-1">
              <Label htmlFor="est">Estimated ($)</Label>
              <Input
                id="est"
                type="number"
                value={form.estimated}
                onChange={(e) => setForm({ ...form, estimated: e.target.value })}
                placeholder="6000"
              />
            </div>
            <div className="flex flex-col gap-1">
              <Label htmlFor="dep">Deposit ($)</Label>
              <Input
                id="dep"
                type="number"
                value={form.deposit}
                onChange={(e) => setForm({ ...form, deposit: e.target.value })}
                placeholder="1500"
              />
            </div>
          </div>
          <div className="flex flex-col gap-1">
            <Label htmlFor="st">Status</Label>
            <select
              id="st"
              value={form.status}
              onChange={(e) => setForm({ ...form, status: e.target.value as BudgetItem["status"] })}
              className="h-10 w-full rounded-xl border border-[var(--border)] bg-white px-3 text-sm capitalize"
            >
              {STATUS.map((s) => (
                <option key={s} value={s} className="capitalize">
                  {s}
                </option>
              ))}
            </select>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <Button variant="ghost" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button onClick={submit} disabled={busy || !form.category || !form.estimated}>
              {busy && <Loader2 className="h-4 w-4 animate-spin" />}
              Save
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
