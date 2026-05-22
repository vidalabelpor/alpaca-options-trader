import { SwipeDeck } from "@/components/vendors/SwipeDeck";

export default function VendorsPage() {
  return (
    <div className="px-4 md:px-10 py-8 max-w-5xl mx-auto">
      <div className="mb-6 text-center md:text-left">
        <p className="text-xs uppercase tracking-[0.3em] text-[var(--muted-foreground)] mb-2">
          Your shortlist starts here
        </p>
        <h1 className="font-serif text-4xl">Match with vendors</h1>
        <p className="text-[var(--muted-foreground)] mt-1">
          Swipe right to save, left to skip, up to super-like.
        </p>
      </div>
      <SwipeDeck />
    </div>
  );
}
