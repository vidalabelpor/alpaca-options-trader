import { nanoid } from "nanoid";
import { getRepo } from "@/lib/data/memory-repo";
import { rankVendors } from "@/lib/vendors/scorer";
import type { BudgetItem, Pin, PinCategory, Task, VendorCategory } from "@/lib/data/types";
import { savePinFromUrl } from "@/lib/pins/save";

export type ToolInvocation = {
  userId: string;
  name: string;
  input: Record<string, unknown>;
};

export type ToolResult = { ok: true; data: unknown } | { ok: false; error: string };

export async function runTool({ userId, name, input }: ToolInvocation): Promise<ToolResult> {
  const repo = getRepo();
  try {
    switch (name) {
      case "update_budget_item": {
        const item: BudgetItem = {
          id: (input.id as string) ?? nanoid(),
          category: String(input.category),
          vendor: (input.vendor as string) || undefined,
          estimated: Number(input.estimated ?? 0),
          actual: input.actual != null ? Number(input.actual) : undefined,
          deposit: input.deposit != null ? Number(input.deposit) : undefined,
          status: (input.status as BudgetItem["status"]) ?? "planned",
          notes: (input.notes as string) || undefined,
          createdAt: new Date().toISOString(),
        };
        const saved = input.id
          ? await repo.updateBudgetItem(userId, item)
          : await repo.addBudgetItem(userId, item);
        return { ok: true, data: saved };
      }
      case "add_task": {
        const task: Task = {
          id: nanoid(),
          title: String(input.title),
          dueDate: (input.dueDate as string) || undefined,
          done: false,
          createdAt: new Date().toISOString(),
        };
        const saved = await repo.addTask(userId, task);
        return { ok: true, data: saved };
      }
      case "save_pin_from_url": {
        const pin = await savePinFromUrl({
          userId,
          url: String(input.url),
          category: input.category as PinCategory,
          caption: (input.caption as string) || undefined,
        });
        return { ok: true, data: pin satisfies Pin };
      }
      case "recommend_vendors": {
        const category = input.category as VendorCategory;
        const count = Number(input.count ?? 3);
        const data = await repo.getUserData(userId);
        const vendors = await repo.listVendors();
        if (!data) return { ok: false, error: "no user" };
        const ranked = await rankVendors({
          context: data.context,
          pins: data.pins,
          vendors,
          excludeVendorIds: new Set(data.swipes.map((s) => s.vendorId)),
          category,
          limit: count,
        });
        return {
          ok: true,
          data: ranked.map((r) => ({
            id: r.vendor.id,
            name: r.vendor.name,
            category: r.vendor.category,
            city: r.vendor.city,
            priceTier: r.vendor.priceTier,
            score: r.score,
            reason: r.reason,
          })),
        };
      }
      default:
        return { ok: false, error: `Unknown tool: ${name}` };
    }
  } catch (err) {
    return { ok: false, error: err instanceof Error ? err.message : String(err) };
  }
}
