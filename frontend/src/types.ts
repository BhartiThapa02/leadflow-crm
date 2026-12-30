export type Status = "new" | "contacted" | "won" | "lost";
export type Urgency = "high" | "medium" | "low";

export interface User { id: number; name: string; email: string; role: "manager" | "salesperson" }
export interface Company { id: number; name: string; form_key: string; reply_within_hours: number; is_demo: boolean }

export interface Insight {
  summary: string; need: string; budget: number | null; people: number | null;
  start_when: string; urgency: Urgency; read_by: string;
}
export interface Lead {
  id: number; name: string; email: string; phone: string; message: string; source: string;
  status: Status; owner: number | null; owner_name: string | null; follow_up_at: string | null;
  first_contacted_at: string | null; created_at: string; insight: Insight | null;
}
export interface Note { id: number; text: string; author: string; created_at: string }
export interface StatusChange { id: number; old_status: Status; new_status: Status; changed_by: string; created_at: string }
export interface Reply {
  id: number; body: string; sources: string[]; written_by: string; status: "draft" | "approved";
  approved_by: string | null; approved_at: string | null; emailed: boolean; created_at: string;
}
export interface LeadDetail extends Lead { notes: Note[]; status_changes: StatusChange[]; replies: Reply[] }
export interface Page<T> { count: number; next: string | null; previous: string | null; results: T[] }
export interface Dashboard {
  counts: Record<Status | "late", number>; average_reply_hours: number | null;
  today: Lead[]; today_total: number; email_connected: boolean; ai_connected: boolean;
}
export interface Reminder { id: number; lead: number; text: string; created_at: string }
export interface Fact { id: number; title: string; content: string }
export interface Answer { answer: string; leads: { id: number; name: string }[]; functions_used: string[] }
export interface Mistake { message: string; field: string; expected: unknown; got: unknown }
export interface QualityRun {
  id: number; reader: string; samples: number; failed: number; accuracy: Record<string, number>;
  mistakes: Mistake[]; average_ms: number; cost_per_1000: number; created_at: string;
}
