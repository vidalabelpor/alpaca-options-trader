import { promises as fs } from "node:fs";
import path from "node:path";
import os from "node:os";
import type { UserData, Vendor } from "./types";
import type { Repository } from "./repository";

type DiskState = {
  users: Record<string, UserData>;
  vendors: Vendor[];
};

const DATA_DIR =
  process.env.BRIDE_AI_DATA_DIR ?? path.join(os.homedir(), ".bride-ai");
const DATA_FILE = path.join(DATA_DIR, "data.json");

let inMemory: DiskState | null = null;
let loadPromise: Promise<DiskState> | null = null;
let writeQueue: Promise<void> = Promise.resolve();

async function ensureLoaded(): Promise<DiskState> {
  if (inMemory) return inMemory;
  if (loadPromise) return loadPromise;
  loadPromise = (async () => {
    try {
      await fs.mkdir(DATA_DIR, { recursive: true });
      const raw = await fs.readFile(DATA_FILE, "utf-8");
      inMemory = JSON.parse(raw) as DiskState;
    } catch {
      inMemory = { users: {}, vendors: [] };
      await persistNow(inMemory);
    }
    return inMemory!;
  })();
  return loadPromise;
}

async function persistNow(state: DiskState) {
  await fs.mkdir(DATA_DIR, { recursive: true });
  const tmp = DATA_FILE + ".tmp";
  await fs.writeFile(tmp, JSON.stringify(state, null, 2));
  await fs.rename(tmp, DATA_FILE);
}

function persist() {
  writeQueue = writeQueue.then(async () => {
    if (!inMemory) return;
    await persistNow(inMemory);
  });
  return writeQueue;
}

function emptyUser(userId: string): UserData {
  return {
    context: { userId, updatedAt: new Date().toISOString() },
    pins: [],
    budget: [],
    tasks: [],
    messages: [],
    swipes: [],
  };
}

async function getOrCreateUser(userId: string): Promise<UserData> {
  const state = await ensureLoaded();
  if (!state.users[userId]) state.users[userId] = emptyUser(userId);
  return state.users[userId];
}

export const memoryRepo: Repository = {
  async getUserData(userId) {
    const state = await ensureLoaded();
    return state.users[userId] ?? null;
  },
  async upsertContext(ctx) {
    const user = await getOrCreateUser(ctx.userId);
    user.context = { ...user.context, ...ctx, updatedAt: new Date().toISOString() };
    await persist();
    return user.context;
  },
  async addPin(userId, pin) {
    const user = await getOrCreateUser(userId);
    user.pins.unshift(pin);
    await persist();
    return pin;
  },
  async listPins(userId) {
    return (await getOrCreateUser(userId)).pins;
  },
  async addBudgetItem(userId, item) {
    const user = await getOrCreateUser(userId);
    user.budget.unshift(item);
    await persist();
    return item;
  },
  async updateBudgetItem(userId, item) {
    const user = await getOrCreateUser(userId);
    const idx = user.budget.findIndex((b) => b.id === item.id);
    if (idx >= 0) user.budget[idx] = { ...user.budget[idx], ...item };
    else user.budget.unshift(item);
    await persist();
    return item;
  },
  async listBudget(userId) {
    return (await getOrCreateUser(userId)).budget;
  },
  async addTask(userId, task) {
    const user = await getOrCreateUser(userId);
    user.tasks.push(task);
    await persist();
    return task;
  },
  async updateTask(userId, task) {
    const user = await getOrCreateUser(userId);
    const idx = user.tasks.findIndex((t) => t.id === task.id);
    if (idx >= 0) user.tasks[idx] = { ...user.tasks[idx], ...task };
    else user.tasks.push(task);
    await persist();
    return task;
  },
  async setTasks(userId, tasks) {
    const user = await getOrCreateUser(userId);
    user.tasks = tasks;
    await persist();
    return tasks;
  },
  async listTasks(userId) {
    return (await getOrCreateUser(userId)).tasks;
  },
  async appendMessage(userId, msg) {
    const user = await getOrCreateUser(userId);
    user.messages.push(msg);
    await persist();
    return msg;
  },
  async listMessages(userId) {
    return (await getOrCreateUser(userId)).messages;
  },
  async listVendors() {
    const state = await ensureLoaded();
    if (state.vendors.length === 0) {
      // Lazy import to avoid circular dependency at module load time.
      const { SEED_VENDORS } = await import("./seed-vendors");
      state.vendors = SEED_VENDORS;
      await persist();
    }
    return state.vendors;
  },
  async seedVendors(vendors) {
    const state = await ensureLoaded();
    if (state.vendors.length === 0) {
      state.vendors = vendors;
      await persist();
    }
  },
  async addVendor(v) {
    const state = await ensureLoaded();
    state.vendors.push(v);
    await persist();
    return v;
  },
  async recordSwipe(userId, swipe) {
    const user = await getOrCreateUser(userId);
    const existing = user.swipes.findIndex((s) => s.vendorId === swipe.vendorId);
    if (existing >= 0) user.swipes[existing] = swipe;
    else user.swipes.push(swipe);
    await persist();
    return swipe;
  },
  async listSwipes(userId) {
    return (await getOrCreateUser(userId)).swipes;
  },
};

export type { Repository } from "./repository";

export function getRepo(): Repository {
  return memoryRepo;
}
