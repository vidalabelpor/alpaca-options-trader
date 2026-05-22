import { nanoid } from "nanoid";
import { getRepo } from "@/lib/data/memory-repo";
import type { Pin, PinCategory } from "@/lib/data/types";

const USER_AGENT =
  "Mozilla/5.0 (compatible; BrideAI/0.1; +https://bride.ai)";

async function fetchHtml(url: string): Promise<string | null> {
  try {
    const res = await fetch(url, {
      headers: { "User-Agent": USER_AGENT, Accept: "text/html,*/*" },
      redirect: "follow",
    });
    if (!res.ok) return null;
    const ct = res.headers.get("content-type") ?? "";
    if (!ct.includes("text/html")) return null;
    return await res.text();
  } catch {
    return null;
  }
}

function extractOgImage(html: string): string | undefined {
  const patterns = [
    /<meta[^>]+property=["']og:image(?::secure_url)?["'][^>]+content=["']([^"']+)["']/i,
    /<meta[^>]+content=["']([^"']+)["'][^>]+property=["']og:image(?::secure_url)?["']/i,
    /<meta[^>]+name=["']twitter:image["'][^>]+content=["']([^"']+)["']/i,
  ];
  for (const p of patterns) {
    const m = html.match(p);
    if (m?.[1]) return m[1];
  }
  return undefined;
}

async function resolveImageUrl(url: string): Promise<string | null> {
  // Try a HEAD first to see if it's already an image
  try {
    const head = await fetch(url, {
      method: "HEAD",
      headers: { "User-Agent": USER_AGENT },
      redirect: "follow",
    });
    const ct = head.headers.get("content-type") ?? "";
    if (ct.startsWith("image/")) return head.url || url;
  } catch {
    // ignore — try HTML path
  }
  const html = await fetchHtml(url);
  if (!html) return null;
  const og = extractOgImage(html);
  return og ?? null;
}

export async function savePinFromUrl(opts: {
  userId: string;
  url: string;
  category: PinCategory;
  caption?: string;
}): Promise<Pin> {
  const imageUrl = (await resolveImageUrl(opts.url)) ?? opts.url;
  const pin: Pin = {
    id: nanoid(),
    category: opts.category,
    imageUrl,
    sourceUrl: opts.url,
    caption: opts.caption,
    createdAt: new Date().toISOString(),
  };
  return getRepo().addPin(opts.userId, pin);
}

export async function savePinFromDataUrl(opts: {
  userId: string;
  dataUrl: string;
  category: PinCategory;
  caption?: string;
}): Promise<Pin> {
  const pin: Pin = {
    id: nanoid(),
    category: opts.category,
    imageUrl: opts.dataUrl,
    caption: opts.caption,
    createdAt: new Date().toISOString(),
  };
  return getRepo().addPin(opts.userId, pin);
}
