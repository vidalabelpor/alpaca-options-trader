import type { Vendor, WeddingContext } from "@/lib/data/types";

export function haversineMiles(
  aLat: number,
  aLng: number,
  bLat: number,
  bLng: number,
): number {
  const R = 3958.8;
  const toRad = (d: number) => (d * Math.PI) / 180;
  const dLat = toRad(bLat - aLat);
  const dLng = toRad(bLng - aLng);
  const lat1 = toRad(aLat);
  const lat2 = toRad(bLat);
  const x =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLng / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(x));
}

const CITY_COORDS: Record<string, [number, number]> = {
  "santa barbara": [34.4208, -119.6982],
  "los angeles": [34.0522, -118.2437],
  malibu: [34.0259, -118.7798],
  brooklyn: [40.6782, -73.9442],
  "new york": [40.7128, -74.006],
  portland: [45.5152, -122.6784],
  charleston: [32.7765, -79.9311],
  "hudson valley": [41.7841, -73.9396],
  miami: [25.7617, -80.1918],
  chicago: [41.8781, -87.6298],
  austin: [30.2672, -97.7431],
  nashville: [36.1627, -86.7816],
  denver: [39.7392, -104.9903],
};

export function guessCoords(loc: string | undefined): [number, number] | null {
  if (!loc) return null;
  const key = loc.toLowerCase();
  for (const [city, coords] of Object.entries(CITY_COORDS)) {
    if (key.includes(city)) return coords;
  }
  return null;
}

export function filterByLocation(
  vendors: Vendor[],
  ctx: WeddingContext,
  radiusMiles = 200,
): Vendor[] {
  const origin = guessCoords(ctx.location);
  if (!origin) return vendors;
  const [lat, lng] = origin;
  return vendors.filter((v) => {
    if (v.lat == null || v.lng == null) return true;
    return haversineMiles(lat, lng, v.lat, v.lng) <= radiusMiles;
  });
}
