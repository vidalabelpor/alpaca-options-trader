import Link from "next/link";
import { Sparkles } from "lucide-react";
import { Input, Label, Textarea } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { saveOnboarding } from "./actions";
import { getUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";

export default async function OnboardingPage() {
  const userId = await getUserId();
  const existing = userId ? await getRepo().getUserData(userId) : null;
  const c = existing?.context;

  return (
    <div className="min-h-screen flex flex-col">
      <header className="px-6 py-5 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-[var(--primary)]" />
          <span className="font-serif text-2xl">Bride AI</span>
        </Link>
      </header>

      <main className="flex-1 flex items-start justify-center px-6 py-10">
        <div className="w-full max-w-xl">
          <p className="text-xs uppercase tracking-[0.3em] text-[var(--muted-foreground)] mb-3">
            Tell me about the day
          </p>
          <h1 className="font-serif text-4xl md:text-5xl mb-2">
            Let&apos;s set the foundation.
          </h1>
          <p className="text-[var(--muted-foreground)] mb-8">
            Just a few details so I can plan around your reality. You can change
            anything later.
          </p>

          <form action={saveOnboarding} className="flex flex-col gap-5">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="flex flex-col gap-2">
                <Label htmlFor="partnerName">Partner&apos;s name</Label>
                <Input
                  id="partnerName"
                  name="partnerName"
                  defaultValue={c?.partnerName ?? ""}
                  placeholder="e.g. Alex"
                />
              </div>
              <div className="flex flex-col gap-2">
                <Label htmlFor="weddingDate">Wedding date</Label>
                <Input
                  id="weddingDate"
                  name="weddingDate"
                  type="date"
                  required
                  defaultValue={c?.weddingDate?.slice(0, 10) ?? ""}
                />
              </div>
            </div>

            <div className="flex flex-col gap-2">
              <Label htmlFor="location">Wedding city / region</Label>
              <Input
                id="location"
                name="location"
                defaultValue={c?.location ?? ""}
                placeholder="e.g. Santa Barbara, CA"
              />
            </div>

            <div className="flex flex-col gap-2">
              <Label htmlFor="budgetCap">Total budget (USD)</Label>
              <Input
                id="budgetCap"
                name="budgetCap"
                type="number"
                min={0}
                step={500}
                defaultValue={c?.budgetCap ?? ""}
                placeholder="40000"
              />
            </div>

            <div className="flex flex-col gap-2">
              <Label htmlFor="styleWords">Style words (comma separated)</Label>
              <Input
                id="styleWords"
                name="styleWords"
                defaultValue={c?.styleWords?.join(", ") ?? ""}
                placeholder="coastal, candlelit, Italian villa"
              />
            </div>

            <div className="flex flex-col gap-2">
              <Label htmlFor="notes">Anything else I should know</Label>
              <Textarea
                id="notes"
                name="notes"
                rows={3}
                defaultValue={c?.notes ?? ""}
                placeholder="Vibes, must-haves, family dynamics, dietary stuff…"
              />
            </div>

            <div className="flex justify-end pt-2">
              <Button type="submit" size="lg">
                Start planning
              </Button>
            </div>
          </form>
        </div>
      </main>
    </div>
  );
}
