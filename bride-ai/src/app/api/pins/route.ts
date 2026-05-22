import { z } from "zod";
import { getUserId } from "@/lib/auth/session";
import { savePinFromUrl, savePinFromDataUrl } from "@/lib/pins/save";
import type { PinCategory } from "@/lib/data/types";

export const runtime = "nodejs";

const Schema = z.object({
  url: z.string().url().optional(),
  dataUrl: z.string().startsWith("data:").optional(),
  category: z.enum(["dress", "venue", "florals", "table", "paper", "beauty", "other"]),
  caption: z.string().max(200).optional(),
});

export async function POST(req: Request) {
  const userId = await getUserId();
  if (!userId) return new Response("No session", { status: 401 });
  const body = await req.json();
  const parsed = Schema.safeParse(body);
  if (!parsed.success) {
    return Response.json({ error: parsed.error.message }, { status: 400 });
  }
  const { url, dataUrl, category, caption } = parsed.data;
  if (!url && !dataUrl) {
    return Response.json({ error: "url or dataUrl required" }, { status: 400 });
  }
  const pin = dataUrl
    ? await savePinFromDataUrl({ userId, dataUrl, category: category as PinCategory, caption })
    : await savePinFromUrl({ userId, url: url!, category: category as PinCategory, caption });
  return Response.json({ pin });
}
