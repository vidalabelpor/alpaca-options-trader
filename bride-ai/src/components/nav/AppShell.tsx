"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  MessageCircle,
  Images,
  Heart,
  Bookmark,
  Wallet,
  CalendarDays,
  Sparkles,
} from "lucide-react";
import { cn, formatCurrency, daysBetween } from "@/lib/utils";

const NAV = [
  { href: "/chat", label: "Chat", icon: MessageCircle },
  { href: "/mood-board", label: "Mood Board", icon: Images },
  { href: "/vendors", label: "Match", icon: Heart },
  { href: "/vendors/shortlist", label: "Shortlist", icon: Bookmark },
  { href: "/budget", label: "Budget", icon: Wallet },
  { href: "/timeline", label: "Timeline", icon: CalendarDays },
];

export function AppShell({
  weddingDate,
  budgetSpent,
  budgetCap,
  children,
}: {
  weddingDate?: string;
  budgetSpent?: number;
  budgetCap?: number;
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const daysAway = weddingDate
    ? daysBetween(new Date(), new Date(weddingDate))
    : undefined;
  return (
    <div className="flex min-h-screen">
      <aside className="hidden md:flex w-60 shrink-0 flex-col border-r border-[var(--border)] bg-[var(--card)]/60 px-4 py-6">
        <Link href="/" className="flex items-center gap-2 px-2 mb-8">
          <Sparkles className="h-5 w-5 text-[var(--primary)]" />
          <span className="font-serif text-2xl">Bride AI</span>
        </Link>
        <nav className="flex flex-col gap-1">
          {NAV.map((item) => {
            const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href + "/"));
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex items-center gap-3 rounded-xl px-3 py-2 text-sm transition",
                  active
                    ? "bg-[var(--primary)] text-[var(--primary-foreground)]"
                    : "text-[var(--foreground)] hover:bg-[var(--muted)]",
                )}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>
      </aside>
      <main className="flex-1 flex flex-col min-w-0">
        <header className="flex items-center justify-between border-b border-[var(--border)] px-6 py-4 bg-[var(--background)]/80 backdrop-blur sticky top-0 z-10">
          <div className="flex md:hidden items-center gap-2">
            <Sparkles className="h-5 w-5 text-[var(--primary)]" />
            <span className="font-serif text-xl">Bride AI</span>
          </div>
          <div className="flex items-center gap-6 text-sm text-[var(--muted-foreground)] ml-auto">
            {daysAway != null && (
              <span>
                <strong className="font-serif text-base text-[var(--foreground)]">
                  {Math.max(0, daysAway)}
                </strong>{" "}
                days to go
              </span>
            )}
            {budgetCap != null && (
              <span>
                <strong className="font-serif text-base text-[var(--foreground)]">
                  {formatCurrency((budgetCap ?? 0) - (budgetSpent ?? 0))}
                </strong>{" "}
                of {formatCurrency(budgetCap)} left
              </span>
            )}
          </div>
        </header>
        <div className="flex-1 min-w-0">{children}</div>
        <nav className="md:hidden border-t border-[var(--border)] bg-[var(--card)] flex justify-around py-2">
          {NAV.map((item) => {
            const active = pathname === item.href || (item.href !== "/" && pathname.startsWith(item.href + "/"));
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex flex-col items-center gap-1 px-2 py-1 text-[10px]",
                  active ? "text-[var(--primary)]" : "text-[var(--muted-foreground)]",
                )}
              >
                <Icon className="h-5 w-5" />
                {item.label}
              </Link>
            );
          })}
        </nav>
      </main>
    </div>
  );
}
