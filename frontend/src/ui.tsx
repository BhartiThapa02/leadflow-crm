import type { ButtonHTMLAttributes, ReactNode } from "react";
import { Link } from "react-router";
import { waiting } from "./format";
import type { Lead, Status, Urgency } from "./types";
import { useSession } from "./auth";

const LOOK = {
  main: "bg-brand text-white hover:bg-brand-dark",
  plain: "border border-edge bg-surface hover:bg-page",
  quiet: "text-brand hover:bg-tint",
  side: "text-side-text hover:bg-side-line",
  danger: "text-late hover:bg-late-soft",
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> { look?: keyof typeof LOOK }

export function Button({ look = "main", className = "", type = "button", ...rest }: ButtonProps) {
  return (
    <button
      type={type}
      className={`inline-flex min-h-10 items-center justify-center gap-2 rounded-lg px-4 py-2 font-medium whitespace-nowrap transition-colors disabled:cursor-not-allowed disabled:opacity-60 ${LOOK[look]} ${className}`}
      {...rest}
    />
  );
}

export function Field({ label, hint, children }: { label: string; hint?: string; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1 block text-sm font-medium">{label}</span>
      {children}
      {hint && <span className="mt-1 block text-sm text-soft">{hint}</span>}
    </label>
  );
}

export function ErrorText({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <p role="alert" className="rounded-lg bg-late-soft px-3 py-2 text-late">
      {error instanceof Error ? error.message : "Something went wrong."}
    </p>
  );
}

export function PageTitle({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <header className="mb-6 flex flex-wrap items-center justify-between gap-3">
      <h1 className="text-3xl">{title}</h1>
      {children}
    </header>
  );
}

export function Empty({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="card px-6 py-12 text-center">
      <p className="text-lg font-semibold">{title}</p>
      <div className="mx-auto mt-1 max-w-md text-soft">{children}</div>
    </div>
  );
}

export const Loading = () => <p className="py-12 text-center text-soft">Loading…</p>;

export const STATUS: Record<Status, string> = { new: "New", contacted: "Contacted", won: "Won", lost: "Lost" };

const STATUS_LOOK: Record<Status, string> = {
  new: "bg-ink text-white", contacted: "bg-tint text-brand-dark",
  won: "bg-brand text-white", lost: "bg-line text-soft",
};

const tag = "inline-block rounded-md px-2 py-0.5 text-sm font-medium whitespace-nowrap";

export const StatusTag = ({ status }: { status: Status }) => (
  <span className={`${tag} ${STATUS_LOOK[status]}`}>{STATUS[status]}</span>
);

const URGENCY: Record<Urgency, [string, string]> = {
  high: ["Urgent", "bg-late-soft text-late"],
  medium: ["Normal", "bg-page text-soft"],
  low: ["No hurry", "bg-page text-soft"],
};

export const UrgencyTag = ({ urgency }: { urgency: Urgency }) => (
  <span className={`${tag} ${URGENCY[urgency][1]}`}>{URGENCY[urgency][0]}</span>
);

/** The waiting clock: a bar that fills up until the company's reply limit. */
export function Clock({ lead }: { lead: Lead }) {
  const { company } = useSession();
  const wait = waiting(lead, company.reply_within_hours);
  if (!wait) return null;
  return (
    <span className="block w-40">
      <span className={`text-sm font-medium tabular-nums ${wait.late ? "text-late" : "text-soft"}`}>{wait.text}</span>
      <span className="mt-1 block h-1.5 overflow-hidden rounded-full bg-line" aria-hidden>
        <span
          className={`block h-full rounded-full ${wait.late ? "bg-late" : "bg-brand"}`}
          style={{ width: `${Math.max(4, wait.part * 100)}%` }}
        />
      </span>
    </span>
  );
}

export function LeadRow({ lead }: { lead: Lead }) {
  return (
    <li>
      <Link
        to={`/leads/${lead.id}`}
        className="grid gap-x-6 gap-y-2 px-5 py-4 transition-colors hover:bg-page sm:grid-cols-[1fr_auto] sm:items-center"
      >
        <span className="min-w-0">
          <span className="flex flex-wrap items-center gap-2">
            <span className="font-semibold">{lead.name}</span>
            <StatusTag status={lead.status} />
            {lead.insight?.urgency === "high" && ["new", "contacted"].includes(lead.status) && <UrgencyTag urgency="high" />}
          </span>
          <span className="mt-1 line-clamp-2 text-soft">{lead.insight?.summary ?? lead.message}</span>
          <span className="mt-1 block text-sm text-soft">{lead.owner_name ?? "No owner yet"}</span>
        </span>
        <Clock lead={lead} />
      </Link>
    </li>
  );
}

export const LeadList = ({ leads }: { leads: Lead[] }) => (
  <ul className="card divide-y divide-line overflow-hidden">{leads.map((lead) => <LeadRow key={lead.id} lead={lead} />)}</ul>
);

export const Logo = () => (
  <span className="flex items-center gap-2 text-xl font-semibold">
    <svg viewBox="0 0 32 32" className="size-7" aria-hidden>
      <rect width="32" height="32" rx="8" className="fill-brand" />
      <path d="M10 8v15h12" fill="none" stroke="white" strokeWidth="4" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
    LeadFlow
  </span>
);
