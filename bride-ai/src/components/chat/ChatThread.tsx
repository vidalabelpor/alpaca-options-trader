"use client";

import { useEffect, useRef, useState } from "react";
import { Send, Sparkles, Loader2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/input";
import type { ChatMessage } from "@/lib/data/types";

type LiveMessage = { id: string; role: "user" | "assistant"; content: string };

const TOOL_LABELS: Record<string, string> = {
  update_budget_item: "Updating budget",
  add_task: "Adding task",
  save_pin_from_url: "Saving pin",
  recommend_vendors: "Finding vendors",
};

export function ChatThread({ initial }: { initial: ChatMessage[] }) {
  const [messages, setMessages] = useState<LiveMessage[]>(
    initial.map((m) => ({ id: m.id, role: m.role, content: m.content })),
  );
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [toolActivity, setToolActivity] = useState<string[]>([]);
  const scrollerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollerRef.current?.scrollTo({
      top: scrollerRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [messages, streaming, toolActivity]);

  const send = async () => {
    if (!input.trim() || streaming) return;
    const userMsg: LiveMessage = {
      id: crypto.randomUUID(),
      role: "user",
      content: input.trim(),
    };
    const assistantMsg: LiveMessage = {
      id: crypto.randomUUID(),
      role: "assistant",
      content: "",
    };
    const history = [...messages, userMsg];
    setMessages([...history, assistantMsg]);
    setInput("");
    setStreaming(true);
    setToolActivity([]);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: history.map((m) => ({ role: m.role, content: m.content })),
        }),
      });
      if (!res.ok || !res.body) {
        const text = await res.text();
        throw new Error(text || `HTTP ${res.status}`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let acc = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n\n");
        buffer = lines.pop() ?? "";
        for (const line of lines) {
          if (!line.startsWith("data:")) continue;
          const json = line.slice(5).trim();
          if (!json) continue;
          let evt: { type: string; [k: string]: unknown };
          try {
            evt = JSON.parse(json);
          } catch {
            continue;
          }
          if (evt.type === "text") {
            acc += String(evt.text ?? "");
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsg.id ? { ...m, content: acc } : m,
              ),
            );
          } else if (evt.type === "tool_start") {
            const label = TOOL_LABELS[String(evt.name)] ?? String(evt.name);
            setToolActivity((p) => [...p, label]);
          } else if (evt.type === "tool_end") {
            setToolActivity((p) => p.slice(0, -1));
          } else if (evt.type === "error") {
            setMessages((prev) =>
              prev.map((m) =>
                m.id === assistantMsg.id
                  ? { ...m, content: `_(error: ${String(evt.error)})_` }
                  : m,
              ),
            );
          }
        }
      }
    } catch (err) {
      const msg = err instanceof Error ? err.message : String(err);
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantMsg.id
            ? { ...m, content: `_(error: ${msg})_` }
            : m,
        ),
      );
    } finally {
      setStreaming(false);
      setToolActivity([]);
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-64px)] md:h-[calc(100vh-64px)]">
      <div ref={scrollerRef} className="flex-1 overflow-y-auto px-4 md:px-10 py-8">
        <div className="max-w-3xl mx-auto flex flex-col gap-6">
          {messages.length === 0 && (
            <div className="text-center py-16">
              <Sparkles className="h-6 w-6 text-[var(--primary)] mx-auto mb-3" />
              <h2 className="font-serif text-3xl mb-2">
                Where do you want to start?
              </h2>
              <p className="text-[var(--muted-foreground)]">
                Try asking what you should be doing right now, or tell me
                a vendor you just booked.
              </p>
            </div>
          )}
          {messages.map((m) => (
            <div
              key={m.id}
              className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={
                  m.role === "user"
                    ? "max-w-[80%] rounded-2xl rounded-br-md bg-[var(--primary)] text-[var(--primary-foreground)] px-4 py-3 whitespace-pre-wrap"
                    : "max-w-[80%] rounded-2xl rounded-bl-md bg-[var(--card)] border border-[var(--border)] px-4 py-3 whitespace-pre-wrap"
                }
              >
                {m.content || (streaming ? (
                  <Loader2 className="h-4 w-4 animate-spin text-[var(--muted-foreground)]" />
                ) : null)}
              </div>
            </div>
          ))}
          {streaming && toolActivity.length > 0 && (
            <div className="text-xs text-[var(--muted-foreground)] flex items-center gap-2">
              <Loader2 className="h-3 w-3 animate-spin" />
              {toolActivity[toolActivity.length - 1]}…
            </div>
          )}
        </div>
      </div>
      <div className="border-t border-[var(--border)] bg-[var(--background)]/80 backdrop-blur px-4 md:px-10 py-4">
        <div className="max-w-3xl mx-auto flex gap-2 items-end">
          <Textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                send();
              }
            }}
            rows={1}
            placeholder="Ask me anything — or tell me what you decided…"
            className="min-h-[44px] max-h-40"
          />
          <Button
            size="icon"
            onClick={send}
            disabled={streaming || !input.trim()}
            aria-label="Send"
          >
            {streaming ? (
              <Loader2 className="h-4 w-4 animate-spin" />
            ) : (
              <Send className="h-4 w-4" />
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}
