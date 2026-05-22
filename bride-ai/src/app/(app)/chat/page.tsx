import { ChatThread } from "@/components/chat/ChatThread";
import { requireUserId } from "@/lib/auth/session";
import { getRepo } from "@/lib/data/memory-repo";

export default async function ChatPage() {
  const userId = await requireUserId();
  const data = await getRepo().getUserData(userId);
  const messages = data?.messages ?? [];
  return <ChatThread initial={messages} />;
}
