import Link from "next/link";
import { redirect } from "next/navigation";
import { getUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";
import { Sparkles, Heart, Wallet, CalendarDays } from "lucide-react";

export default async function Landing() {
  const userId = await getUserId();
  if (userId) {
    const data = await getRepo().getUserData(userId);
    if (data?.context.weddingDate) {
      redirect("/chat");
    }
  }

  return (
    <div className="flex flex-col">
      <header className="px-6 py-5 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Sparkles className="h-5 w-5 text-[var(--primary)]" />
          <span className="font-serif text-2xl">Bride AI</span>
        </div>
        <Link
          href="/onboarding"
          className="text-sm text-[var(--muted-foreground)] hover:text-[var(--foreground)]"
        >
          Get started →
        </Link>
      </header>

      <section className="max-w-3xl mx-auto px-6 py-16 md:py-24 text-center">
        <p className="text-xs uppercase tracking-[0.3em] text-[var(--muted-foreground)] mb-6">
          You said yes. Now what?
        </p>
        <h1 className="font-serif text-5xl md:text-7xl leading-[1.05] tracking-tight mb-6">
          Your wedding planner,<br />best friend, and<br /> creative director —{" "}
          <em className="text-[var(--primary)]">in one place.</em>
        </h1>
        <p className="text-lg text-[var(--muted-foreground)] max-w-xl mx-auto mb-10">
          Bride AI helps you turn the dream wedding in your head into a real one
          — building your vision, your shortlist, your budget, and your
          timeline as you chat.
        </p>
        <Link
          href="/onboarding"
          className="inline-flex items-center justify-center gap-2 h-12 px-8 rounded-full bg-[var(--primary)] text-[var(--primary-foreground)] hover:opacity-90 transition"
        >
          Start planning
        </Link>
      </section>

      <section className="max-w-5xl mx-auto px-6 pb-24 grid md:grid-cols-4 gap-6">
        {[
          {
            icon: Sparkles,
            title: "AI Chat",
            body: "A planner who knows your date, budget, and taste — and can act on what you say.",
          },
          {
            icon: Heart,
            title: "Vendor Match",
            body: "Swipe through vendors curated to your vibe, location, and budget.",
          },
          {
            icon: Wallet,
            title: "Budget",
            body: "Every booking tracked, every dollar accounted for, no more spreadsheets.",
          },
          {
            icon: CalendarDays,
            title: "Timeline",
            body: "A timeline anchored to your wedding date that knows what's next.",
          },
        ].map(({ icon: Icon, title, body }) => (
          <div
            key={title}
            className="rounded-2xl bg-[var(--card)] border border-[var(--border)] p-6"
          >
            <Icon className="h-5 w-5 text-[var(--primary)] mb-3" />
            <div className="font-serif text-xl mb-1">{title}</div>
            <div className="text-sm text-[var(--muted-foreground)]">{body}</div>
          </div>
        ))}
      </section>
    </div>
  );
}
