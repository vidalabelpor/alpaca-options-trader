import type Anthropic from "@anthropic-ai/sdk";

export const TOOLS: Anthropic.Tool[] = [
  {
    name: "update_budget_item",
    description:
      "Create or update a budget line item. Use whenever the user mentions a vendor cost, deposit, or booking. Set `id` only when editing an existing item.",
    input_schema: {
      type: "object" as const,
      properties: {
        id: { type: "string", description: "Existing item id (omit to create)" },
        category: { type: "string", description: "Budget category, e.g. 'Venue', 'Photography'" },
        vendor: { type: "string", description: "Vendor name if known" },
        estimated: { type: "number", description: "Estimated total cost in USD" },
        actual: { type: "number", description: "Final/contracted cost in USD" },
        deposit: { type: "number", description: "Deposit paid in USD" },
        status: { type: "string", enum: ["planned", "booked", "paid"] },
        notes: { type: "string" },
      },
      required: ["category", "estimated"],
    },
  },
  {
    name: "add_task",
    description:
      "Add a task to the wedding planning timeline. Use when the user asks to remember something or sets a deadline.",
    input_schema: {
      type: "object" as const,
      properties: {
        title: { type: "string" },
        dueDate: { type: "string", description: "ISO date string (YYYY-MM-DD)" },
      },
      required: ["title"],
    },
  },
  {
    name: "save_pin_from_url",
    description:
      "Save an inspiration image from a URL the user pasted (Pinterest, Instagram, or any direct image URL).",
    input_schema: {
      type: "object" as const,
      properties: {
        url: { type: "string", description: "Full URL to the image or pin" },
        category: {
          type: "string",
          enum: ["dress", "venue", "florals", "table", "paper", "beauty", "other"],
        },
        caption: { type: "string" },
      },
      required: ["url", "category"],
    },
  },
  {
    name: "recommend_vendors",
    description:
      "Surface vendors that match the bride's vibe. Returns a ranked shortlist for the given category.",
    input_schema: {
      type: "object" as const,
      properties: {
        category: {
          type: "string",
          enum: [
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
          ],
        },
        count: { type: "number", description: "How many to return (default 3)" },
      },
      required: ["category"],
    },
  },
];
