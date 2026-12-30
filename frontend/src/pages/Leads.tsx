import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { api } from "../api";
import type { Lead, Page } from "../types";
import { Button, Empty, ErrorText, Field, LeadList, Loading, PageTitle, STATUS } from "../ui";

const PAGE_SIZE = 25;

export default function Leads() {
  // The filters live in the address, so a filtered list can be bookmarked and "back" works.
  const [params, setParams] = useSearchParams();
  const [adding, setAdding] = useState(false);
  const { data, error } = useQuery({
    queryKey: ["leads", params.toString()],
    queryFn: () => api<Page<Lead>>(`leads/?${params}`),
    placeholderData: keepPreviousData,
  });
  const page = Number(params.get("page") ?? 1);
  const set = (name: string, value: string) => {
    const next = new URLSearchParams(params);
    if (value) next.set(name, value); else next.delete(name);
    if (name !== "page") next.delete("page");
    setParams(next, { replace: name === "search" });
  };

  return (
    <>
      <PageTitle title="Leads">
        <Button onClick={() => setAdding(!adding)} aria-expanded={adding}><Plus size={18} /> Add a lead</Button>
      </PageTitle>
      {adding && <AddLead onClose={() => setAdding(false)} />}
      <div className="mb-4 grid gap-3 sm:grid-cols-[1fr_auto_auto_auto]">
        <input className="field" type="search" placeholder="Search name, email or message" aria-label="Search leads"
          defaultValue={params.get("search") ?? ""} onChange={(event) => set("search", event.target.value)} />
        <select className="field" aria-label="Status" value={params.get("status") ?? ""} onChange={(event) => set("status", event.target.value)}>
          <option value="">Any status</option>
          {Object.entries(STATUS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
        <select className="field" aria-label="Urgency" value={params.get("urgency") ?? ""} onChange={(event) => set("urgency", event.target.value)}>
          <option value="">Any urgency</option>
          <option value="high">Urgent</option><option value="medium">Normal</option><option value="low">No hurry</option>
        </select>
        <select className="field" aria-label="Whose leads" value={params.get("late") ? "late" : params.get("mine") ? "mine" : ""}
          onChange={(event) => {
            const next = new URLSearchParams(params);
            ["late", "mine", "page"].forEach((name) => next.delete(name));
            if (event.target.value) next.set(event.target.value, "true");
            setParams(next);
          }}>
          <option value="">All leads</option><option value="mine">My leads</option><option value="late">Late follow-ups</option>
        </select>
      </div>
      <ErrorText error={error} />
      {!data ? !error && <Loading /> : data.results.length ? <LeadList leads={data.results} /> : (
        <Empty title="No leads here">{params.size ? "Try fewer filters." : "Add one, or share your enquiry form from Settings."}</Empty>
      )}
      {data && data.count > PAGE_SIZE && (
        <div className="mt-4 flex items-center justify-between">
          <Button look="plain" disabled={!data.previous} onClick={() => set("page", String(page - 1))}>Newer</Button>
          <span className="text-soft">Page {page} of {Math.ceil(data.count / PAGE_SIZE)}</span>
          <Button look="plain" disabled={!data.next} onClick={() => set("page", String(page + 1))}>Older</Button>
        </div>
      )}
    </>
  );
}

function AddLead({ onClose }: { onClose: () => void }) {
  const go = useNavigate();
  const queries = useQueryClient();
  const add = useMutation({
    mutationFn: (data: unknown) => api<Lead>("leads/", "POST", data),
    onSuccess: (lead) => { queries.invalidateQueries(); go(`/leads/${lead.id}`); },
  });
  return (
    <form className="card mb-6 space-y-4 p-6" onSubmit={(event) => { event.preventDefault(); add.mutate(Object.fromEntries(new FormData(event.currentTarget))); }}>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Customer name"><input className="field" name="name" maxLength={120} required autoFocus /></Field>
        <Field label="Came from">
          <select className="field" name="source" defaultValue="phone">
            <option value="phone">Phone</option><option value="email">Email</option><option value="website">Website</option><option value="other">Other</option>
          </select>
        </Field>
        <Field label="Email"><input className="field" name="email" type="email" /></Field>
        <Field label="Phone"><input className="field" name="phone" type="tel" maxLength={30} /></Field>
      </div>
      <Field label="What do they want?"><textarea className="field min-h-24" name="message" maxLength={4000} required /></Field>
      <ErrorText error={add.error} />
      <div className="flex gap-2">
        <Button type="submit" disabled={add.isPending}>{add.isPending ? "Saving…" : "Save lead"}</Button>
        <Button look="quiet" onClick={onClose}>Cancel</Button>
      </div>
    </form>
  );
}
