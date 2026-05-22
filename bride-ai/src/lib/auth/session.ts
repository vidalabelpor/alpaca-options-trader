import { cookies } from "next/headers";

export const SESSION_COOKIE = "bride_ai_uid";

export async function getUserId(): Promise<string | null> {
  const store = await cookies();
  return store.get(SESSION_COOKIE)?.value ?? null;
}

export async function requireUserId(): Promise<string> {
  const uid = await getUserId();
  if (!uid) throw new Error("No user session — middleware should have set it.");
  return uid;
}
