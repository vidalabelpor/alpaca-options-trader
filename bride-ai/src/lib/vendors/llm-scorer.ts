import { GoogleGenAI } from "@google/genai";
import type { Pin, Vendor, WeddingContext } from "@/lib/data/types";

let client: GoogleGenAI | null = null;
function getClient() {
  if (client) return client;
  const apiKey = process.env.GOOGLE_API_KEY;
  if (!apiKey) throw new Error("GOOGLE_API_KEY not set");
  client = new GoogleGenAI({ apiKey });
  return client;
}

const cache = new Map<string, { score: number; reason: string }>();

function fallbackReason(vendor: Vendor, context: WeddingContext): string {
  const tagMatches: string[] = [];
  const styleWords = context.styleWords ?? [];
  for (const tag of vendor.styleTags) {
    if (styleWords.some((w) => tag.toLowerCase().includes(w.toLowerCase()) || w.toLowerCase().includes(tag.toLowerCase()))) {
      tagMatches.push(tag);
    }
  }
  if (tagMatches.length) {
    return `${vendor.name}'s ${tagMatches.slice(0, 2).join(" + ")} portfolio aligns with your ${styleWords.slice(0, 2).join(", ") || "style"}.`;
  }
  return `${vendor.name} brings a ${vendor.styleTags.slice(0, 2).join(", ")} aesthetic.`;
}

export async function scoreVendorWithLLM(args: {
  vendor: Vendor;
  context: WeddingContext;
  pins: Pin[];
}): Promise<{ score: number; reason: string }> {
  const { vendor, context, pins } = args;
  const cacheKey =
    vendor.id +
    "|" +
    (context.styleWords ?? []).join(",") +
    "|" +
    pins
      .map((p) => p.imageUrl)
      .slice(0, 4)
      .join(",");
  const cached = cache.get(cacheKey);
  if (cached) return cached;

  if (!process.env.GOOGLE_API_KEY) {
    const reason = fallbackReason(vendor, context);
    return { score: 55, reason };
  }

  try {
    const genai = getClient();
    const prompt = `You are scoring a wedding vendor against a bride's aesthetic preferences.

Bride's style words: ${(context.styleWords ?? []).join(", ") || "(none)"}
Bride's notes: ${context.notes ?? "(none)"}
Wedding location: ${context.location ?? "(none)"}

Vendor: ${vendor.name} — ${vendor.category}
Vendor style tags: ${vendor.styleTags.join(", ")}
Vendor bio: ${vendor.bio ?? ""}
Vendor portfolio: ${vendor.portfolioImageUrls.slice(0, 4).join(", ")}
Bride's saved inspiration: ${pins.map((p) => p.imageUrl).slice(0, 4).join(", ")}

Return a JSON object with:
- "score": integer 0–100 for how well this vendor matches the bride's vibe
- "reason": a single warm sentence (under 25 words) explaining why, referencing specific style words or aesthetic notes

Respond with ONLY the JSON object, no prose.`;

    const res = await genai.models.generateContent({
      model: "gemini-2.5-flash",
      contents: prompt,
      config: {
        responseMimeType: "application/json",
        responseSchema: {
          type: "object",
          properties: {
            score: { type: "integer" },
            reason: { type: "string" },
          },
          required: ["score", "reason"],
        },
      },
    });

    const text = res.text ?? "";
    const parsed = JSON.parse(text) as { score: number; reason: string };
    const result = {
      score: Math.max(0, Math.min(100, Math.round(parsed.score))),
      reason: parsed.reason.trim(),
    };
    cache.set(cacheKey, result);
    return result;
  } catch {
    const reason = fallbackReason(vendor, context);
    return { score: 50, reason };
  }
}
