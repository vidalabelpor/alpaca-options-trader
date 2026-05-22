import Anthropic from "@anthropic-ai/sdk";

export const CHAT_MODEL = process.env.ANTHROPIC_MODEL ?? "claude-sonnet-4-6";
export const MAX_TOKENS = 1500;

let client: Anthropic | null = null;

export function getAnthropic(): Anthropic {
  if (!client) {
    const apiKey = process.env.ANTHROPIC_API_KEY;
    if (!apiKey) throw new Error("ANTHROPIC_API_KEY is not set");
    client = new Anthropic({ apiKey });
  }
  return client;
}
