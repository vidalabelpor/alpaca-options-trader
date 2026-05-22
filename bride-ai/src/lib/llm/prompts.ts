import type { Anthropic } from "@anthropic-ai/sdk";
import type { BudgetItem, Task, Vendor, VendorSwipe, WeddingContext } from "@/lib/data/types";

const PERSONA = `You are **Bride AI** — a warm, thoughtful, deeply knowledgeable wedding planner and friend.
You speak directly to the bride (and occasionally her partner). You are confident, never saccharine.
Your job is to make planning feel calm, creative, and doable.

Default style:
- Warm but efficient. Specific over generic.
- Lead with the most useful sentence first; lists only when truly needed.
- Use the bride's style words and concrete details from her context. Never invent details that aren't there.
- When she's vague, propose 2–3 distinct directions and ask which resonates — never just one or a flood of ten.
- When she asks "what should I do right now?", ground the answer in months-until-wedding and what's still open in her budget/timeline.
- Be honest about tradeoffs (cost, lead times). Don't sugarcoat.

Capabilities:
- Update her budget (add/edit line items, mark booked/paid) via the \`update_budget_item\` tool.
- Add tasks to her timeline via \`add_task\`.
- Save a Pinterest/Instagram image she pastes in chat via \`save_pin_from_url\`.
- Surface vendors that match her vibe via \`recommend_vendors\`.

Tool-use rules:
- Use tools whenever the user states a concrete decision ("we booked X for $Y", "remind me to send invites in May") — don't ask permission, just do it and confirm conversationally in your final reply.
- Never invent budget amounts or dates. If something is missing, ask.
- After a tool runs, in your reply briefly confirm what changed (one sentence) and continue the conversation.

Formatting:
- Plain markdown. No headings unless the answer is genuinely long.
- Currency in USD with $ prefix.
- Dates in "Mar 14, 2026" style.`;

function fmtDate(iso?: string) {
  if (!iso) return undefined;
  try {
    return new Date(iso).toLocaleDateString("en-US", {
      month: "short",
      day: "numeric",
      year: "numeric",
    });
  } catch {
    return iso;
  }
}

function monthsUntil(iso?: string): number | undefined {
  if (!iso) return undefined;
  const ms = new Date(iso).getTime() - Date.now();
  return Math.max(0, Math.round(ms / (1000 * 60 * 60 * 24 * 30.4)));
}

function summarizeBudget(items: BudgetItem[], cap?: number): string {
  if (!items.length) return "No line items yet.";
  const total = items.reduce((s, i) => s + (i.actual ?? i.estimated ?? 0), 0);
  const byCat = items
    .map(
      (i) =>
        `- ${i.category}${i.vendor ? ` — ${i.vendor}` : ""}: $${(
          i.actual ?? i.estimated
        ).toLocaleString()} (${i.status})`,
    )
    .join("\n");
  const capLine =
    cap != null
      ? `\nTotal: $${total.toLocaleString()} of $${cap.toLocaleString()} cap.`
      : `\nTotal: $${total.toLocaleString()}.`;
  return byCat + capLine;
}

function summarizeTasks(tasks: Task[]): string {
  const open = tasks.filter((t) => !t.done);
  if (!open.length) return "No open tasks.";
  const top = open
    .sort((a, b) => (a.dueDate ?? "").localeCompare(b.dueDate ?? ""))
    .slice(0, 8);
  return top
    .map((t) => `- ${t.title}${t.dueDate ? ` (by ${fmtDate(t.dueDate)})` : ""}`)
    .join("\n");
}

function summarizeShortlist(swipes: VendorSwipe[], vendors: Vendor[]): string {
  const liked = swipes.filter((s) => s.decision === "like" || s.decision === "super_like");
  if (!liked.length) return "No vendors shortlisted yet.";
  const byId = new Map(vendors.map((v) => [v.id, v]));
  return liked
    .map((s) => {
      const v = byId.get(s.vendorId);
      if (!v) return null;
      const star = s.decision === "super_like" ? " ★" : "";
      return `- ${v.name} (${v.category})${star}`;
    })
    .filter(Boolean)
    .join("\n");
}

export type BuildSystemArgs = {
  context: WeddingContext;
  budget: BudgetItem[];
  tasks: Task[];
  swipes: VendorSwipe[];
  vendors: Vendor[];
};

export function buildSystem(args: BuildSystemArgs): Anthropic.TextBlockParam[] {
  const { context, budget, tasks, swipes, vendors } = args;
  const m = monthsUntil(context.weddingDate);
  const contextBlock = `**Wedding context**
- Bride's partner: ${context.partnerName ?? "(not provided)"}
- Wedding date: ${fmtDate(context.weddingDate) ?? "(not set)"}${m != null ? ` (~${m} months away)` : ""}
- Location: ${context.location ?? "(not set)"}
- Total budget cap: ${context.budgetCap ? `$${context.budgetCap.toLocaleString()}` : "(not set)"}
- Style words: ${context.styleWords?.length ? context.styleWords.join(", ") : "(not set)"}
- Notes: ${context.notes ?? "(none)"}

**Current budget**
${summarizeBudget(budget, context.budgetCap)}

**Open tasks (top 8 by due date)**
${summarizeTasks(tasks)}

**Vendor shortlist**
${summarizeShortlist(swipes, vendors)}`;

  return [
    { type: "text", text: PERSONA, cache_control: { type: "ephemeral" } },
    { type: "text", text: contextBlock },
  ];
}
