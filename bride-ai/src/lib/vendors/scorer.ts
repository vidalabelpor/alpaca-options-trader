import type {
  Pin,
  Vendor,
  VendorCategory,
  WeddingContext,
} from "@/lib/data/types";
import { filterByLocation, guessCoords, haversineMiles } from "./filters";
import { scoreVendorWithLLM } from "./llm-scorer";

export type ScoredVendor = {
  vendor: Vendor;
  score: number;
  reason: string;
};

export type RankArgs = {
  context: WeddingContext;
  pins: Pin[];
  vendors: Vendor[];
  excludeVendorIds?: Set<string>;
  category?: VendorCategory;
  limit?: number;
};

function tokenize(words: string[] | undefined): Set<string> {
  if (!words) return new Set();
  return new Set(
    words.flatMap((w) =>
      w.toLowerCase().split(/[\s,-]+/).filter(Boolean),
    ),
  );
}

function tagOverlapScore(
  styleWords: string[] | undefined,
  styleTags: string[],
): { score: number; matches: string[] } {
  const wTokens = tokenize(styleWords);
  const matches: string[] = [];
  for (const tag of styleTags) {
    const tagTokens = tokenize([tag]);
    for (const t of tagTokens) {
      if (wTokens.has(t)) {
        matches.push(tag);
        break;
      }
    }
  }
  const score = Math.min(matches.length / 3, 1);
  return { score, matches };
}

function pinCategoryFor(vCat: VendorCategory): Pin["category"] | null {
  switch (vCat) {
    case "florist":
      return "florals";
    case "venue":
      return "venue";
    case "dress":
      return "dress";
    case "stationery":
      return "paper";
    case "makeup":
    case "hair":
      return "beauty";
    case "catering":
      return "table";
    default:
      return null;
  }
}

export async function rankVendors(args: RankArgs): Promise<ScoredVendor[]> {
  const {
    context,
    pins,
    vendors,
    excludeVendorIds,
    category,
    limit = 10,
  } = args;

  const origin = guessCoords(context.location);

  let pool = vendors;
  if (category) pool = pool.filter((v) => v.category === category);
  if (excludeVendorIds && excludeVendorIds.size > 0)
    pool = pool.filter((v) => !excludeVendorIds.has(v.id));
  pool = filterByLocation(pool, context, 500);

  if (pool.length === 0) return [];

  const relevantPins = category
    ? pins.filter((p) => p.category === pinCategoryFor(category))
    : pins;

  // Cheap scoring first
  const baseScored = pool.map((v) => {
    const { score: tagScore, matches } = tagOverlapScore(
      context.styleWords,
      v.styleTags,
    );
    let distance: number | undefined;
    if (origin && v.lat != null && v.lng != null) {
      distance = haversineMiles(origin[0], origin[1], v.lat, v.lng);
    }
    const locScore = distance == null ? 0.5 : Math.max(0, 1 - distance / 300);
    const cheap = Math.round((tagScore * 0.6 + locScore * 0.4) * 100);
    return { vendor: v, cheapScore: cheap, matches, distance };
  });

  baseScored.sort((a, b) => b.cheapScore - a.cheapScore);
  const topN = baseScored.slice(0, Math.max(limit, 6));

  // Refine with LLM (in parallel)
  const refined = await Promise.all(
    topN.map(async (b) => {
      const llm = await scoreVendorWithLLM({
        vendor: b.vendor,
        context,
        pins: relevantPins.slice(0, 4),
      });
      const finalScore = Math.round(b.cheapScore * 0.35 + llm.score * 0.65);
      let reason = llm.reason;
      if (b.distance != null && b.vendor.city) {
        reason += ` Based in ${b.vendor.city} (${Math.round(b.distance)} mi away).`;
      }
      return {
        vendor: b.vendor,
        score: finalScore,
        reason,
      } satisfies ScoredVendor;
    }),
  );

  refined.sort((a, b) => b.score - a.score);
  return refined.slice(0, limit);
}
