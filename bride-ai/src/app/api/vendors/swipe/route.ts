import { z } from "zod";
import { getUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";

const Schema = z.object({
  vendorId: z.string(),
  decision: z.enum(["like", "pass", "super_like"]),
  matchScore: z.number().optional(),
  reason: z.string().optional(),
});

export async function POST(req: Request) {
  const userId = await getUserId();
  if (!userId) return new Response("No session", { status: 401 });
  const body = Schema.safeParse(await req.json());
  if (!body.success) return Response.json({ error: body.error.message }, { status: 400 });
  const saved = await getRepo().recordSwipe(userId, {
    ...body.data,
    createdAt: new Date().toISOString(),
  });
  return Response.json({ swipe: saved });
}
