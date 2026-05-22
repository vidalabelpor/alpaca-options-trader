import { z } from "zod";
import { nanoid } from "nanoid";
import { getUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";
import type { BudgetItem } from "@/lib/data/types";

const Schema = z.object({
  id: z.string().optional(),
  category: z.string().min(1),
  vendor: z.string().optional(),
  estimated: z.coerce.number().nonnegative(),
  actual: z.coerce.number().nonnegative().optional(),
  deposit: z.coerce.number().nonnegative().optional(),
  status: z.enum(["planned", "booked", "paid"]),
  notes: z.string().optional(),
});

export async function POST(req: Request) {
  const userId = await getUserId();
  if (!userId) return new Response("No session", { status: 401 });
  const body = Schema.safeParse(await req.json());
  if (!body.success) return Response.json({ error: body.error.message }, { status: 400 });
  const item: BudgetItem = {
    id: body.data.id ?? nanoid(),
    category: body.data.category,
    vendor: body.data.vendor || undefined,
    estimated: body.data.estimated,
    actual: body.data.actual,
    deposit: body.data.deposit,
    status: body.data.status,
    notes: body.data.notes,
    createdAt: new Date().toISOString(),
  };
  const repo = getRepo();
  const saved = body.data.id
    ? await repo.updateBudgetItem(userId, item)
    : await repo.addBudgetItem(userId, item);
  return Response.json({ item: saved });
}
