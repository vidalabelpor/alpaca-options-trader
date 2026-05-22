import { requireUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";
import { PinGrid } from "@/components/moodboard/PinGrid";
import { PinUpload } from "@/components/moodboard/PinUpload";
import { GenerateDialog } from "@/components/moodboard/GenerateDialog";

export default async function MoodBoardPage() {
  const userId = await requireUserId();
  const pins = await getRepo().listPins(userId);

  return (
    <div className="px-4 md:px-10 py-8 max-w-6xl mx-auto">
      <div className="flex items-end justify-between mb-8 gap-4 flex-wrap">
        <div>
          <p className="text-xs uppercase tracking-[0.3em] text-[var(--muted-foreground)] mb-2">
            Your vision
          </p>
          <h1 className="font-serif text-4xl">Mood board</h1>
        </div>
        <div className="flex gap-2">
          <GenerateDialog pins={pins} />
          <PinUpload />
        </div>
      </div>
      <PinGrid pins={pins} />
    </div>
  );
}
