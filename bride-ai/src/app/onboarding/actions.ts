"use server";

import { revalidatePath } from "next/cache";
import { redirect } from "next/navigation";
import { z } from "zod";
import { requireUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";
import { buildDefaultTimeline } from "@/lib/data/default-timeline";
import { SEED_VENDORS } from "@/lib/data/seed-vendors";

const Schema = z.object({
  partnerName: z.string().trim().max(80).optional(),
  weddingDate: z.string().trim().min(1, "Pick a date"),
  location: z.string().trim().max(120).optional(),
  budgetCap: z.coerce.number().positive().optional(),
  styleWords: z
    .string()
    .trim()
    .optional()
    .transform((s) =>
      s ? s.split(",").map((w) => w.trim()).filter(Boolean) : [],
    ),
  notes: z.string().trim().max(500).optional(),
});

export async function saveOnboarding(formData: FormData) {
  const userId = await requireUserId();
  const parsed = Schema.parse({
    partnerName: formData.get("partnerName"),
    weddingDate: formData.get("weddingDate"),
    location: formData.get("location"),
    budgetCap: formData.get("budgetCap") || undefined,
    styleWords: formData.get("styleWords"),
    notes: formData.get("notes"),
  });

  const repo = getRepo();
  await repo.seedVendors(SEED_VENDORS);
  await repo.upsertContext({
    userId,
    partnerName: parsed.partnerName || undefined,
    weddingDate: new Date(parsed.weddingDate).toISOString(),
    location: parsed.location || undefined,
    budgetCap: parsed.budgetCap,
    styleWords: parsed.styleWords,
    notes: parsed.notes || undefined,
    updatedAt: new Date().toISOString(),
  });

  const existingTasks = await repo.listTasks(userId);
  if (existingTasks.length === 0) {
    await repo.setTasks(
      userId,
      buildDefaultTimeline(new Date(parsed.weddingDate).toISOString()),
    );
  }

  revalidatePath("/");
  redirect("/chat");
}
