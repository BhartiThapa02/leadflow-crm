import type { Lead } from "./types";

const HOUR = 3_600_000;

export function duration(ms: number) {
  const hours = Math.floor(ms / HOUR);
  if (hours < 1) return `${Math.max(1, Math.floor(ms / 60_000))} min`;
  if (hours < 48) return `${hours} h`;
  return `${Math.floor(hours / 24)} days`;
}

export const ago = (date: string) => `${duration(Date.now() - Date.parse(date))} ago`;

export const dateTime = (date: string) =>
  new Date(date).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit" });

export const money = (amount: number) => `₹${amount.toLocaleString("en-IN")}`;

export const readerName = (name: string) =>
  ({ rules: "keyword rules", template: "a template", person: "a person" })[name] ?? name;

/** How long the customer has waited, and whether that is too long. */
export function waiting(lead: Lead, limitHours: number) {
  if (lead.status === "new") {
    const ms = Date.now() - Date.parse(lead.created_at);
    return { text: `Waiting ${duration(ms)}`, late: ms > limitHours * HOUR, part: Math.min(1, ms / (limitHours * HOUR)) };
  }
  if (lead.status === "contacted" && lead.follow_up_at) {
    const ms = Date.parse(lead.follow_up_at) - Date.now();
    return ms < 0
      ? { text: `Follow-up late by ${duration(-ms)}`, late: true, part: 1 }
      : { text: `Follow up in ${duration(ms)}`, late: false, part: 0 };
  }
  return null;
}

/** Date for an <input type="datetime-local">, in the person's own time zone. */
export function toInput(date: string | null) {
  if (!date) return "";
  const d = new Date(date);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60_000).toISOString().slice(0, 16);
}
