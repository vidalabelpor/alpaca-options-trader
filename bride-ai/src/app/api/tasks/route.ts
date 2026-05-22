import { z } from "zod";
import { nanoid } from "nanoid";
import { getUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";
import type { Task } from "@/lib/data/types";

const CreateSchema = z.object({
  title: z.string().min(1),
  dueDate: z.string().optional(),
});

const UpdateSchema = z.object({
  id: z.string(),
  done: z.boolean().optional(),
  title: z.string().optional(),
  dueDate: z.string().optional(),
});

export async function POST(req: Request) {
  const userId = await getUserId();
  if (!userId) return new Response("No session", { status: 401 });
  const body = CreateSchema.safeParse(await req.json());
  if (!body.success) return Response.json({ error: body.error.message }, { status: 400 });
  const t: Task = {
    id: nanoid(),
    title: body.data.title,
    dueDate: body.data.dueDate,
    done: false,
    createdAt: new Date().toISOString(),
  };
  const saved = await getRepo().addTask(userId, t);
  return Response.json({ task: saved });
}

export async function PATCH(req: Request) {
  const userId = await getUserId();
  if (!userId) return new Response("No session", { status: 401 });
  const body = UpdateSchema.safeParse(await req.json());
  if (!body.success) return Response.json({ error: body.error.message }, { status: 400 });
  const repo = getRepo();
  const list = await repo.listTasks(userId);
  const existing = list.find((t) => t.id === body.data.id);
  if (!existing) return Response.json({ error: "Not found" }, { status: 404 });
  const updated: Task = {
    ...existing,
    done: body.data.done ?? existing.done,
    title: body.data.title ?? existing.title,
    dueDate: body.data.dueDate ?? existing.dueDate,
  };
  await repo.updateTask(userId, updated);
  return Response.json({ task: updated });
}
