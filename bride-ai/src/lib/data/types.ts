export type PinCategory =
  | "dress"
  | "venue"
  | "florals"
  | "table"
  | "paper"
  | "beauty"
  | "other";

export type VendorCategory =
  | "photographer"
  | "videographer"
  | "florist"
  | "venue"
  | "catering"
  | "dj"
  | "band"
  | "makeup"
  | "hair"
  | "dress"
  | "planner"
  | "stationery";

export const VENDOR_CATEGORIES: VendorCategory[] = [
  "photographer",
  "videographer",
  "florist",
  "venue",
  "catering",
  "dj",
  "band",
  "makeup",
  "hair",
  "dress",
  "planner",
  "stationery",
];

export const VENDOR_CATEGORY_LABELS: Record<VendorCategory, string> = {
  photographer: "Photographer",
  videographer: "Videographer",
  florist: "Florist",
  venue: "Venue",
  catering: "Catering",
  dj: "DJ",
  band: "Band",
  makeup: "Makeup Artist",
  hair: "Hair Stylist",
  dress: "Dress Designer",
  planner: "Planner",
  stationery: "Stationery",
};

export type WeddingContext = {
  userId: string;
  partnerName?: string;
  weddingDate?: string;
  location?: string;
  budgetCap?: number;
  styleWords?: string[];
  notes?: string;
  updatedAt: string;
};

export type Pin = {
  id: string;
  category: PinCategory;
  imageUrl: string;
  sourceUrl?: string;
  caption?: string;
  generated?: boolean;
  createdAt: string;
};

export type BudgetItem = {
  id: string;
  category: string;
  vendor?: string;
  estimated: number;
  actual?: number;
  deposit?: number;
  status: "planned" | "booked" | "paid";
  notes?: string;
  createdAt: string;
};

export type Task = {
  id: string;
  title: string;
  dueDate?: string;
  monthsBefore?: number;
  done: boolean;
  createdAt: string;
};

export type ToolCall = {
  id: string;
  name: string;
  input: Record<string, unknown>;
  result?: unknown;
};

export type ChatMessage = {
  id: string;
  role: "user" | "assistant";
  content: string;
  toolCalls?: ToolCall[];
  createdAt: string;
};

export type Vendor = {
  id: string;
  name: string;
  category: VendorCategory;
  instagramHandle?: string;
  portfolioImageUrls: string[];
  bio?: string;
  styleTags: string[];
  city?: string;
  lat?: number;
  lng?: number;
  priceTier?: 1 | 2 | 3 | 4;
  websiteUrl?: string;
};

export type VendorSwipe = {
  vendorId: string;
  decision: "like" | "pass" | "super_like";
  matchScore?: number;
  reason?: string;
  createdAt: string;
};

export type UserData = {
  context: WeddingContext;
  pins: Pin[];
  budget: BudgetItem[];
  tasks: Task[];
  messages: ChatMessage[];
  swipes: VendorSwipe[];
};
