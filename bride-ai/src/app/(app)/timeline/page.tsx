import { requireUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";
import { TimelineList } from "@/components/timeline/TimelineList";

export default async function TimelinePage() {
  const userId = await requireUserId();
  const tasks = await getRepo().listTasks(userId);

  return (
    <div className="px-4 md:px-10 py-8 max-w-3xl mx-auto">
      <div className="mb-8">
        <p className="text-xs uppercase tracking-[0.3em] text-[var(--muted-foreground)] mb-2">
          The road there
        </p>
        <h1 className="font-serif text-4xl">Timeline</h1>
      </div>
      <TimelineList tasks={tasks} />
    </div>
  );
}
