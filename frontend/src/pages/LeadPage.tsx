import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Check, Mail, Phone, RefreshCw, Trash2 } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { api } from "../api";
import { useSession } from "../auth";
import { ago, dateTime, money, readerName, toInput } from "../format";
import type { LeadDetail, Reply, Status, User } from "../types";
import { Button, Clock, ErrorText, Field, Loading, STATUS, UrgencyTag } from "../ui";

export default function LeadPage() {
  const { id } = useParams();
  const { data: lead, error } = useQuery({
    queryKey: ["lead", id],
    queryFn: () => api<LeadDetail>(`leads/${id}/`),
    // A new lead is still being read in the background. Look again until the draft is ready,
    // but stop after two minutes in case the job was lost.
    refetchInterval: ({ state }) => {
      const now = state.data;
      const justCreated = now && Date.now() - Date.parse(now.created_at) < 120_000;
      return justCreated && !now.replies.length ? 2_000 : false;
    },
  });
  if (error) return <ErrorText error={error} />;
  if (!lead) return <Loading />;

  return (
    <>
      <Link to="/leads" className="mb-4 inline-flex items-center gap-1 font-medium text-brand hover:underline"><ArrowLeft size={16} /> All leads</Link>
      <header className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-3xl">{lead.name}</h1>
          <p className="mt-2 flex flex-wrap gap-x-5 gap-y-1">
            {lead.email && <a className="inline-flex items-center gap-1.5 text-brand hover:underline" href={`mailto:${lead.email}`}><Mail size={16} /> {lead.email}</a>}
            {lead.phone && <a className="inline-flex items-center gap-1.5 text-brand hover:underline" href={`tel:${lead.phone}`}><Phone size={16} /> {lead.phone}</a>}
          </p>
        </div>
        <Clock lead={lead} />
      </header>
      <div className="grid items-start gap-6 lg:grid-cols-[1fr_18rem]">
        <div className="space-y-6">
          <Message lead={lead} />
          <ReplyBox lead={lead} />
          <Notes lead={lead} />
        </div>
        <div className="space-y-6">
          <Manage key={lead.id} lead={lead} />
          <History lead={lead} />
        </div>
      </div>
    </>
  );
}

/** Save something, then load the lead and the lists again. */
function useLeadAction<T>(action: (value: T) => Promise<unknown>) {
  const queries = useQueryClient();
  return useMutation({ mutationFn: action, onSuccess: () => queries.invalidateQueries() });
}

function Message({ lead }: { lead: LeadDetail }) {
  const read = lead.insight;
  const facts = read ? ([
    ["Need", read.need], ["Budget", read.budget !== null && money(read.budget)],
    ["People", read.people], ["Start", read.start_when],
  ] as const).filter(([, value]) => value) : [];
  return (
    <section className="card overflow-hidden">
      <div className="p-5">
        <h2 className="sr-only">Enquiry</h2>
        <p className="text-lg whitespace-pre-wrap">{lead.message}</p>
        <p className="mt-2 text-sm text-soft">From {lead.source}, {ago(lead.created_at)}</p>
      </div>
      <div className="border-t border-line bg-tint/50 p-5">
        {read ? (
          <>
            <div className="flex flex-wrap items-center gap-2"><UrgencyTag urgency={read.urgency} /><span className="text-sm text-soft">{read.read_by === "sample" ? "Sample data" : `Read by ${readerName(read.read_by)}`}</span></div>
            {read.read_by !== "rules" && <p className="mt-2">{read.summary}</p>}
            {facts.length > 0 && (
              <dl className="mt-3 grid grid-cols-2 gap-4 sm:grid-cols-4">
                {facts.map(([name, value]) => <div key={name}><dt className="text-sm text-soft">{name}</dt><dd className="font-semibold">{value}</dd></div>)}
              </dl>
            )}
          </>
        ) : <p className="text-soft">Reading the message…</p>}
      </div>
    </section>
  );
}

function ReplyBox({ lead }: { lead: LeadDetail }) {
  const draft = lead.replies.find((reply) => reply.status === "draft");
  const write = useLeadAction(() => api(`leads/${lead.id}/draft/`, "POST"));
  return (
    <section className="card p-5">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-xl">Reply</h2>
        <Button look="quiet" disabled={write.isPending} onClick={() => {
          if (!draft || confirm("Replace this draft with a new one?")) write.mutate(undefined);
        }}>
          <RefreshCw size={16} /> {write.isPending ? "Writing…" : draft ? "Write a new draft" : "Write a draft"}
        </Button>
      </div>
      <ErrorText error={write.error} />
      {draft && <Draft key={draft.id} reply={draft} />}
      {!draft && !lead.replies.length && <p className="text-soft">No draft yet.</p>}
      {lead.replies.filter((reply) => reply.status === "approved").map((reply) => (
        <article key={reply.id} className="mt-4 rounded-lg bg-page p-4 first:mt-0">
          <p className="whitespace-pre-wrap">{reply.body}</p>
          <p className="mt-3 text-sm text-soft">
            Approved by {reply.approved_by ?? "a former teammate"}, {dateTime(reply.approved_at!)}. {reply.emailed ? `Emailed to ${lead.email}.` : "Not emailed by LeadFlow."}
          </p>
          {!reply.emailed && lead.email && (
            <a className="mt-2 inline-flex items-center gap-1.5 font-medium text-brand underline" href={`mailto:${lead.email}?subject=${encodeURIComponent("Your enquiry")}&body=${encodeURIComponent(reply.body)}`}>
              <Mail size={16} /> Open in your email app
            </a>
          )}
        </article>
      ))}
    </section>
  );
}

function Draft({ reply }: { reply: Reply }) {
  const [body, setBody] = useState(reply.body);
  const changed = body !== reply.body;
  const save = useLeadAction(() => api(`replies/${reply.id}/`, "PATCH", { body }));
  const approve = useLeadAction(async () => {
    if (changed) await api(`replies/${reply.id}/`, "PATCH", { body });
    await api(`replies/${reply.id}/`, "POST");
  });
  return (
    <>
      <textarea className="field min-h-72 leading-relaxed" aria-label="Draft reply" maxLength={5000} value={body} onChange={(event) => setBody(event.target.value)} />
      <p className="mt-2 text-sm text-soft">
        {reply.written_by === "sample" ? "Sample draft." : `Drafted by ${readerName(reply.written_by)}.`}{" "}
        {reply.sources.length ? `Facts used: ${reply.sources.join(", ")}.` : "No company facts used, so check every detail."}
      </p>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <Button disabled={approve.isPending || !body.trim()} onClick={() => approve.mutate(undefined)}><Check size={18} /> {approve.isPending ? "Approving…" : "Approve reply"}</Button>
        {changed && <Button look="plain" disabled={save.isPending || !body.trim()} onClick={() => save.mutate(undefined)}>Save draft</Button>}
      </div>
      <div className="mt-3"><ErrorText error={approve.error ?? save.error} /></div>
    </>
  );
}

function Manage({ lead }: { lead: LeadDetail }) {
  const { user } = useSession();
  const go = useNavigate();
  const team = useQuery({ queryKey: ["team"], queryFn: () => api<User[]>("auth/team/") });
  const update = useLeadAction((change: Partial<LeadDetail>) => api(`leads/${lead.id}/`, "PATCH", change));
  const [followUp, setFollowUp] = useState(toInput(lead.follow_up_at));
  const queries = useQueryClient();
  const remove = useMutation({
    mutationFn: () => api(`leads/${lead.id}/`, "DELETE"),
    onSuccess: () => {
      go("/leads");
      queries.removeQueries({ queryKey: ["lead"] });
      queries.invalidateQueries();
    },
  });
  return (
    <section className="card space-y-4 p-5">
      <h2 className="sr-only">Manage lead</h2>
      <Field label="Status">
        <select className="field" value={lead.status} disabled={update.isPending} onChange={(event) => update.mutate({ status: event.target.value as Status })}>
          {Object.entries(STATUS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </Field>
      <Field label="Owner">
        <select className="field" value={lead.owner ?? ""} disabled={update.isPending} onChange={(event) => update.mutate({ owner: event.target.value ? Number(event.target.value) : null })}>
          <option value="">No owner yet</option>
          {team.data?.map((person) => <option key={person.id} value={person.id}>{person.name}</option>)}
        </select>
      </Field>
      <Field label="Follow up on">
        <input className="field" type="datetime-local" value={followUp} onChange={(event) => setFollowUp(event.target.value)} />
      </Field>
      {followUp !== toInput(lead.follow_up_at) && (
        <Button look="plain" className="w-full" disabled={update.isPending} onClick={() => update.mutate({ follow_up_at: followUp ? new Date(followUp).toISOString() : null })}>
          {followUp ? "Save follow-up date" : "Remove follow-up date"}
        </Button>
      )}
      <ErrorText error={update.error ?? remove.error} />
      {user.role === "manager" && (
        <Button look="danger" className="-ml-3 !px-3" disabled={remove.isPending} onClick={() => {
          if (confirm(`Delete ${lead.name} and all notes and replies? This can't be undone.`)) remove.mutate();
        }}><Trash2 size={16} /> Delete lead</Button>
      )}
    </section>
  );
}

function Notes({ lead }: { lead: LeadDetail }) {
  const [text, setText] = useState("");
  const add = useLeadAction(() => api(`leads/${lead.id}/notes/`, "POST", { text }).then(() => setText("")));
  return (
    <section className="card p-5">
      <h2 className="text-xl">Notes</h2>
      <p className="text-soft">Only your team sees these.</p>
      <form className="mt-3 flex items-start gap-2" onSubmit={(event) => { event.preventDefault(); add.mutate(undefined); }}>
        <textarea className="field min-h-10" rows={1} aria-label="New note" placeholder="What happened?" maxLength={2000} value={text} onChange={(event) => setText(event.target.value)} />
        <Button type="submit" look="plain" disabled={!text.trim() || add.isPending}>Add note</Button>
      </form>
      <ErrorText error={add.error} />
      <ul className="mt-4 space-y-3">
        {lead.notes.map((note) => (
          <li key={note.id}><p className="whitespace-pre-wrap">{note.text}</p><p className="text-sm text-soft">{note.author}, {dateTime(note.created_at)}</p></li>
        ))}
      </ul>
    </section>
  );
}

function History({ lead }: { lead: LeadDetail }) {
  return (
    <section className="card p-5">
      <h2 className="mb-3 text-xl">History</h2>
      <ol className="space-y-3">
        {lead.status_changes.map((change) => (
          <li key={change.id}>{STATUS[change.old_status]} to <strong>{STATUS[change.new_status]}</strong><p className="text-sm text-soft">{change.changed_by}, {dateTime(change.created_at)}</p></li>
        ))}
        <li>Enquiry received<p className="text-sm text-soft">{dateTime(lead.created_at)}</p></li>
      </ol>
    </section>
  );
}
