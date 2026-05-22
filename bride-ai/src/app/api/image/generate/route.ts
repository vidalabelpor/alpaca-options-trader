import { z } from "zod";
import { nanoid } from "nanoid";
import { getUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";
import { generateMoodImage } from "@/lib/image/gemini";
import type { Pin, PinCategory } from "@/lib/data/types";

export const runtime = "nodejs";
export const maxDuration = 60;

const Schema = z.object({
  prompt: z.string().min(1).max(500),
  pinIds: z.array(z.string()).min(0).max(4),
  category: z.enum(["dress", "venue", "florals", "table", "paper", "beauty", "other"]),
});

export async function POST(req: Request) {
  const userId = await getUserId();
  if (!userId) return new Response("No session", { status: 401 });
  const body = Schema.safeParse(await req.json());
  if (!body.success) return Response.json({ error: body.error.message }, { status: 400 });

  const repo = getRepo();
  const allPins = await repo.listPins(userId);
  const refs = body.data.pinIds
    .map((id) => allPins.find((p) => p.id === id))
    .filter(Boolean) as Pin[];

  const { dataUrl } = await generateMoodImage({
    prompt: body.data.prompt,
    referenceImageUrls: refs.map((p) => p.imageUrl),
  });

  const pin: Pin = {
    id: nanoid(),
    category: body.data.category as PinCategory,
    imageUrl: dataUrl,
    caption: body.data.prompt,
    generated: true,
    createdAt: new Date().toISOString(),
  };
  await repo.addPin(userId, pin);
  return Response.json({ pin });
}
