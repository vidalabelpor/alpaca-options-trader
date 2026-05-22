import { getUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";
import { rankVendors } from "@/lib/vendors/scorer";
import type { VendorCategory } from "@/lib/data/types";
import { VENDOR_CATEGORIES } from "@/lib/data/types";

export const runtime = "nodejs";
export const maxDuration = 60;

export async function GET(req: Request) {
  const userId = await getUserId();
  if (!userId) return new Response("No session", { status: 401 });
  const url = new URL(req.url);
  const category = url.searchParams.get("category") as VendorCategory | null;
  const limit = Number(url.searchParams.get("limit") ?? 10);

  const repo = getRepo();
  const data = await repo.getUserData(userId);
  if (!data) return Response.json({ items: [] });
  const vendors = await repo.listVendors();

  const ranked = await rankVendors({
    context: data.context,
    pins: data.pins,
    vendors,
    excludeVendorIds: new Set(data.swipes.map((s) => s.vendorId)),
    category: category && VENDOR_CATEGORIES.includes(category) ? category : undefined,
    limit,
  });

  return Response.json({
    items: ranked.map((r) => ({
      vendor: r.vendor,
      score: r.score,
      reason: r.reason,
    })),
  });
}
