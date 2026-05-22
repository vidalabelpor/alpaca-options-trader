import type {
  BudgetItem,
  ChatMessage,
  Pin,
  Task,
  UserData,
  Vendor,
  VendorSwipe,
  WeddingContext,
} from "./types";

export interface Repository {
  getUserData(userId: string): Promise<UserData | null>;
  upsertContext(ctx: WeddingContext): Promise<WeddingContext>;
  addPin(userId: string, pin: Pin): Promise<Pin>;
  listPins(userId: string): Promise<Pin[]>;
  addBudgetItem(userId: string, item: BudgetItem): Promise<BudgetItem>;
  updateBudgetItem(userId: string, item: BudgetItem): Promise<BudgetItem>;
  listBudget(userId: string): Promise<BudgetItem[]>;
  addTask(userId: string, task: Task): Promise<Task>;
  updateTask(userId: string, task: Task): Promise<Task>;
  setTasks(userId: string, tasks: Task[]): Promise<Task[]>;
  listTasks(userId: string): Promise<Task[]>;
  appendMessage(userId: string, msg: ChatMessage): Promise<ChatMessage>;
  listMessages(userId: string): Promise<ChatMessage[]>;
  listVendors(): Promise<Vendor[]>;
  seedVendors(vendors: Vendor[]): Promise<void>;
  addVendor(v: Vendor): Promise<Vendor>;
  recordSwipe(userId: string, swipe: VendorSwipe): Promise<VendorSwipe>;
  listSwipes(userId: string): Promise<VendorSwipe[]>;
}
