import { requireUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";
import { BudgetTable } from "@/components/budget/BudgetTable";

export default async function BudgetPage() {
  const userId = await requireUserId();
  const data = await getRepo().getUserData(userId);
  const items = data?.budget ?? [];
  const cap = data?.context.budgetCap;

  return (
    <div className="px-4 md:px-10 py-8 max-w-5xl mx-auto">
      <div className="mb-8">
        <p className="text-xs uppercase tracking-[0.3em] text-[var(--muted-foreground)] mb-2">
          The money
        </p>
        <h1 className="font-serif text-4xl">Budget</h1>
      </div>
      <BudgetTable items={items} cap={cap} />
    </div>
  );
}
