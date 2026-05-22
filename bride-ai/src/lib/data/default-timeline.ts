import { nanoid } from "nanoid";
import type { Task } from "./types";

type Template = { title: string; monthsBefore: number };

const TEMPLATE: Template[] = [
  { title: "Set the overall budget and savings plan", monthsBefore: 12 },
  { title: "Draft the guest list", monthsBefore: 12 },
  { title: "Book the venue", monthsBefore: 11 },
  { title: "Book the photographer", monthsBefore: 10 },
  { title: "Book the videographer", monthsBefore: 10 },
  { title: "Choose & order the wedding dress", monthsBefore: 9 },
  { title: "Book the caterer", monthsBefore: 9 },
  { title: "Book the florist", monthsBefore: 8 },
  { title: "Book the DJ / band", monthsBefore: 8 },
  { title: "Send save-the-dates", monthsBefore: 7 },
  { title: "Book hair & makeup artists", monthsBefore: 6 },
  { title: "Plan the honeymoon", monthsBefore: 6 },
  { title: "Order invitations & stationery", monthsBefore: 5 },
  { title: "First dress fitting", monthsBefore: 4 },
  { title: "Send invitations", monthsBefore: 3 },
  { title: "Finalize ceremony details with officiant", monthsBefore: 2 },
  { title: "Apply for marriage license", monthsBefore: 2 },
  { title: "Final dress fitting", monthsBefore: 1 },
  { title: "Final headcount to caterer", monthsBefore: 1 },
  { title: "Create the day-of timeline", monthsBefore: 1 },
  { title: "Pack for the honeymoon", monthsBefore: 0 },
];

export function buildDefaultTimeline(weddingDateIso: string | undefined): Task[] {
  const now = new Date().toISOString();
  if (!weddingDateIso) {
    return TEMPLATE.map((t) => ({
      id: nanoid(),
      title: t.title,
      monthsBefore: t.monthsBefore,
      done: false,
      createdAt: now,
    }));
  }
  const wedding = new Date(weddingDateIso);
  return TEMPLATE.map((t) => {
    const due = new Date(wedding);
    due.setMonth(due.getMonth() - t.monthsBefore);
    return {
      id: nanoid(),
      title: t.title,
      monthsBefore: t.monthsBefore,
      dueDate: due.toISOString(),
      done: false,
      createdAt: now,
    };
  });
}
