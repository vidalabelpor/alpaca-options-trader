import { redirect } from "next/navigation";
import { AppShell } from "@/components/nav/AppShell";
import { getUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";

export default async function AppLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const userId = await getUserId();
  if (!userId) redirect("/onboarding");
  const data = await getRepo().getUserData(userId);
  if (!data?.context.weddingDate) redirect("/onboarding");

  const spent = data.budget.reduce(
    (s, i) => s + (i.actual ?? i.estimated ?? 0),
    0,
  );

  return (
    <AppShell
      weddingDate={data.context.weddingDate}
      budgetCap={data.context.budgetCap}
      budgetSpent={spent}
    >
      {children}
    </AppShell>
  );
}
