import { Star, Heart, MapPin } from "lucide-react";
import { Card } from "@/components/ui/card";
import { requireUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";
import { VENDOR_CATEGORY_LABELS, type Vendor, type VendorCategory } from "@/lib/data/types";

export default async function ShortlistPage() {
  const userId = await requireUserId();
  const repo = getRepo();
  const data = await repo.getUserData(userId);
  const vendors = await repo.listVendors();
  const byId = new Map(vendors.map((v) => [v.id, v]));

  const liked = (data?.swipes ?? []).filter(
    (s) => s.decision === "like" || s.decision === "super_like",
  );

  const byCategory = new Map<VendorCategory, { vendor: Vendor; superLike: boolean; reason?: string }[]>();
  for (const s of liked) {
    const v = byId.get(s.vendorId);
    if (!v) continue;
    const list = byCategory.get(v.category) ?? [];
    list.push({ vendor: v, superLike: s.decision === "super_like", reason: s.reason });
    byCategory.set(v.category, list);
  }

  return (
    <div className="px-4 md:px-10 py-8 max-w-5xl mx-auto">
      <div className="mb-8">
        <p className="text-xs uppercase tracking-[0.3em] text-[var(--muted-foreground)] mb-2">
          Saved for the dream team
        </p>
        <h1 className="font-serif text-4xl">Shortlist</h1>
      </div>

      {byCategory.size === 0 ? (
        <Card className="p-10 text-center text-[var(--muted-foreground)]">
          Nothing saved yet — head to Match and swipe right on anyone who feels
          like your wedding.
        </Card>
      ) : (
        <div className="flex flex-col gap-8">
          {[...byCategory.entries()].map(([cat, list]) => (
            <section key={cat}>
              <h2 className="font-serif text-2xl mb-3">
                {VENDOR_CATEGORY_LABELS[cat]}
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {list.map(({ vendor, superLike, reason }) => (
                  <Card key={vendor.id} className="overflow-hidden flex flex-col">
                    <div className="aspect-[4/3] bg-[var(--muted)] relative">
                      {/* eslint-disable-next-line @next/next/no-img-element */}
                      <img
                        src={vendor.portfolioImageUrls[0]}
                        alt={vendor.name}
                        className="w-full h-full object-cover"
                      />
                      <div className="absolute top-3 right-3">
                        {superLike ? (
                          <span className="bg-[var(--primary)] text-[var(--primary-foreground)] rounded-full p-1.5 inline-flex">
                            <Star className="h-3.5 w-3.5" />
                          </span>
                        ) : (
                          <span className="bg-white/90 text-[var(--primary)] rounded-full p-1.5 inline-flex">
                            <Heart className="h-3.5 w-3.5" />
                          </span>
                        )}
                      </div>
                    </div>
                    <div className="p-4 flex-1 flex flex-col">
                      <div className="font-serif text-xl">{vendor.name}</div>
                      {vendor.city && (
                        <div className="text-xs text-[var(--muted-foreground)] flex items-center gap-1 mt-1">
                          <MapPin className="h-3 w-3" /> {vendor.city}
                          {vendor.priceTier && (
                            <span className="ml-2">{"$".repeat(vendor.priceTier)}</span>
                          )}
                        </div>
                      )}
                      {reason && (
                        <p className="text-xs text-[var(--muted-foreground)] mt-3 line-clamp-3">
                          {reason}
                        </p>
                      )}
                    </div>
                  </Card>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
