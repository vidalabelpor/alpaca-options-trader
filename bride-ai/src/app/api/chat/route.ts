import type Anthropic from "@anthropic-ai/sdk";
import { nanoid } from "nanoid";
import { getAnthropic, CHAT_MODEL, MAX_TOKENS } from "@/lib/llm/anthropic";
import { buildSystem } from "@/lib/llm/prompts";
import { TOOLS } from "@/lib/llm/tools";
import { getRepo } from "@/lib/data/memory-repo";
import { getUserId } from "@/lib/auth/session";
import { runTool } from "@/lib/llm/run-tool";
import type { ChatMessage } from "@/lib/data/types";

export const runtime = "nodejs";
export const maxDuration = 60;

type ClientMessage = { role: "user" | "assistant"; content: string };

type AnthropicMessage = Anthropic.MessageParam;

function toAnthropicMessages(history: ClientMessage[]): AnthropicMessage[] {
  return history.map((m) => ({ role: m.role, content: m.content }));
}

export async function POST(req: Request) {
  const userId = await getUserId();
  if (!userId) {
    return new Response("No session", { status: 401 });
  }

  const body = (await req.json()) as { messages: ClientMessage[] };
  const userText = body.messages[body.messages.length - 1]?.content ?? "";

  const repo = getRepo();
  const data = (await repo.getUserData(userId)) ?? null;
  if (!data?.context.weddingDate) {
    return new Response("Onboarding incomplete", { status: 400 });
  }
  const vendors = await repo.listVendors();

  const system = buildSystem({
    context: data.context,
    budget: data.budget,
    tasks: data.tasks,
    swipes: data.swipes,
    vendors,
  });

  await repo.appendMessage(userId, {
    id: nanoid(),
    role: "user",
    content: userText,
    createdAt: new Date().toISOString(),
  });

  const messages: AnthropicMessage[] = toAnthropicMessages(body.messages);
  const anthropic = getAnthropic();

  const encoder = new TextEncoder();
  const stream = new ReadableStream<Uint8Array>({
    async start(controller) {
      const send = (obj: unknown) =>
        controller.enqueue(encoder.encode(`data: ${JSON.stringify(obj)}\n\n`));
      let assistantText = "";
      try {
        // Agentic loop — keep calling Claude as long as it returns tool_use
        for (let step = 0; step < 5; step++) {
          let finalAssistant: Anthropic.Message | undefined;
          let stepText = "";
          let usage:
            | {
                input_tokens: number;
                output_tokens: number;
                cache_creation_input_tokens?: number;
                cache_read_input_tokens?: number;
              }
            | undefined;

          await anthropic.messages
            .stream({
              model: CHAT_MODEL,
              max_tokens: MAX_TOKENS,
              system,
              tools: TOOLS,
              messages,
            })
            .on("text", (delta) => {
              stepText += delta;
              send({ type: "text", text: delta });
            })
            .on("finalMessage", (msg) => {
              finalAssistant = msg;
              if (msg.usage) usage = msg.usage as typeof usage;
            })
            .finalMessage();

          if (!finalAssistant) break;
          assistantText += stepText;
          messages.push({
            role: "assistant",
            content: finalAssistant.content,
          });

          const toolUses = finalAssistant.content.filter(
            (b): b is Anthropic.ToolUseBlock => b.type === "tool_use",
          );

          if (toolUses.length === 0) {
            if (usage) send({ type: "usage", usage });
            break;
          }

          const toolResults: Anthropic.ToolResultBlockParam[] = [];
          for (const t of toolUses) {
            send({ type: "tool_start", name: t.name, input: t.input });
            const result = await runTool({
              userId,
              name: t.name,
              input: t.input as Record<string, unknown>,
            });
            send({ type: "tool_end", name: t.name, result });
            toolResults.push({
              type: "tool_result",
              tool_use_id: t.id,
              content: JSON.stringify(result),
            });
          }
          messages.push({ role: "user", content: toolResults });
        }

        await repo.appendMessage(userId, {
          id: nanoid(),
          role: "assistant",
          content: assistantText,
          createdAt: new Date().toISOString(),
        } satisfies ChatMessage);

        send({ type: "done" });
      } catch (err) {
        const msg = err instanceof Error ? err.message : String(err);
        send({ type: "error", error: msg });
      } finally {
        controller.close();
      }
    },
  });

  return new Response(stream, {
    headers: {
      "Content-Type": "text/event-stream; charset=utf-8",
      "Cache-Control": "no-cache, no-transform",
      Connection: "keep-alive",
    },
  });
}
