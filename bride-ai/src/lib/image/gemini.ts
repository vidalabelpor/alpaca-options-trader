import { GoogleGenAI } from "@google/genai";

let client: GoogleGenAI | null = null;
function getClient() {
  if (client) return client;
  const apiKey = process.env.GOOGLE_API_KEY;
  if (!apiKey) throw new Error("GOOGLE_API_KEY not set");
  client = new GoogleGenAI({ apiKey });
  return client;
}

async function urlToInline(url: string): Promise<{ inlineData: { mimeType: string; data: string } }> {
  if (url.startsWith("data:")) {
    const m = url.match(/^data:([^;]+);base64,(.+)$/);
    if (!m) throw new Error("Bad data URL");
    return { inlineData: { mimeType: m[1], data: m[2] } };
  }
  const res = await fetch(url, { redirect: "follow" });
  if (!res.ok) throw new Error(`fetch ${url}: ${res.status}`);
  const ct = res.headers.get("content-type") ?? "image/jpeg";
  const buf = Buffer.from(await res.arrayBuffer());
  return { inlineData: { mimeType: ct, data: buf.toString("base64") } };
}

export async function generateMoodImage(opts: {
  prompt: string;
  referenceImageUrls: string[];
}): Promise<{ dataUrl: string }> {
  const genai = getClient();
  const parts: Array<
    { text: string } | { inlineData: { mimeType: string; data: string } }
  > = [];
  parts.push({
    text: `You are a wedding visual director. Generate a single beautiful, photo-realistic image that captures the bride's vision:

${opts.prompt}

Use the attached reference images for vibe, color palette, and texture — synthesize them rather than copying. Output a single image.`,
  });
  for (const url of opts.referenceImageUrls.slice(0, 4)) {
    try {
      parts.push(await urlToInline(url));
    } catch {
      // skip unreachable refs
    }
  }

  const res = await genai.models.generateContent({
    model: "gemini-2.5-flash-image",
    contents: [{ role: "user", parts }],
  });

  const candidate = res.candidates?.[0];
  const out = candidate?.content?.parts?.find(
    (p) => p.inlineData?.data && p.inlineData.mimeType?.startsWith("image/"),
  );
  if (!out?.inlineData) {
    throw new Error("Gemini did not return an image");
  }
  const mime = out.inlineData.mimeType ?? "image/png";
  return { dataUrl: `data:${mime};base64,${out.inlineData.data}` };
}
