import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";
import { api } from "../api";
import { useAuth, useSession } from "../auth";
import type { Company, User } from "../types";
import { Button, ErrorText, Field, PageTitle } from "../ui";

export default function Settings() {
  const { user, company } = useSession();
  const manager = user.role === "manager";
  return (
    <>
      <PageTitle title="Settings" />
      <div className="max-w-2xl space-y-6">
        <EnquiryLink company={company} />
        {manager && <CompanyForm company={company} />}
        <Team manager={manager} />
      </div>
    </>
  );
}

function EnquiryLink({ company }: { company: Company }) {
  const link = `${location.origin}/enquiry/${company.form_key}`;
  const [copied, setCopied] = useState(false);
  return (
    <section className="card p-6">
      <h2 className="text-xl">Your enquiry form</h2>
      <p className="mt-1 text-soft">Link to this page from your website. Every message becomes a lead.</p>
      <div className="mt-4 flex flex-wrap gap-2">
        <input className="field min-w-60 flex-1" readOnly value={link} aria-label="Enquiry form link" onFocus={(event) => event.target.select()} />
        <Button look="plain" onClick={() => navigator.clipboard.writeText(link).then(() => setCopied(true))}>{copied ? "Copied" : "Copy link"}</Button>
        <a href={link} target="_blank" rel="noreferrer" className="inline-flex min-h-10 items-center px-3 font-medium text-brand underline">Open form</a>
      </div>
    </section>
  );
}

function CompanyForm({ company }: { company: Company }) {
  const { setCompany } = useAuth();
  const save = useMutation({ mutationFn: (data: unknown) => api<Company>("auth/company/", "PATCH", data), onSuccess: setCompany });
  return (
    <form className="card space-y-4 p-6" onSubmit={(event) => { event.preventDefault(); save.mutate(Object.fromEntries(new FormData(event.currentTarget))); }}>
      <h2 className="text-xl">Company</h2>
      <Field label="Name"><input className="field" name="name" maxLength={120} defaultValue={company.name} required /></Field>
      <Field label="Reply within this many hours" hint="After this, a new lead turns red and the team gets a reminder.">
        <input className="field" name="reply_within_hours" type="number" min={1} max={720} defaultValue={company.reply_within_hours} required />
      </Field>
      <ErrorText error={save.error} />
      <div className="flex items-center gap-3"><Button type="submit" disabled={save.isPending}>Save</Button>{save.isSuccess && <span role="status" className="text-brand">Saved</span>}</div>
    </form>
  );
}

function Team({ manager }: { manager: boolean }) {
  const queries = useQueryClient();
  const form = useRef<HTMLFormElement>(null);
  const team = useQuery({ queryKey: ["team"], queryFn: () => api<User[]>("auth/team/") });
  const add = useMutation({
    mutationFn: (data: unknown) => api("auth/team/", "POST", data),
    onSuccess: () => { queries.invalidateQueries({ queryKey: ["team"] }); form.current?.reset(); },
  });
  return (
    <section className="card p-6">
      <h2 className="text-xl">Team</h2>
      <ul className="mt-3 divide-y divide-line">
        {team.data?.map((person) => (
          <li key={person.id} className="flex flex-wrap justify-between gap-x-4 py-3"><span><span className="font-medium">{person.name}</span><span className="block text-sm break-all text-soft">{person.email}</span></span><span className="text-soft capitalize">{person.role}</span></li>
        ))}
      </ul>
      {manager && (
        <form ref={form} className="mt-4 grid gap-4 border-t border-line pt-5 sm:grid-cols-2" onSubmit={(event) => { event.preventDefault(); add.mutate(Object.fromEntries(new FormData(event.currentTarget))); }}>
          <h3 className="text-lg sm:col-span-2">Add a teammate</h3>
          <Field label="Name"><input className="field" name="name" maxLength={150} autoComplete="off" required /></Field>
          <Field label="Role"><select className="field" name="role"><option value="salesperson">Salesperson</option><option value="manager">Manager</option></select></Field>
          <Field label="Email"><input className="field" name="email" type="email" autoComplete="off" required /></Field>
          <Field label="First password" hint="Tell them this password yourself."><input className="field" name="password" type="password" minLength={8} autoComplete="new-password" required /></Field>
          <div className="space-y-3 sm:col-span-2"><ErrorText error={add.error} /><Button type="submit" look="plain" disabled={add.isPending}>Add teammate</Button></div>
        </form>
      )}
    </section>
  );
}
