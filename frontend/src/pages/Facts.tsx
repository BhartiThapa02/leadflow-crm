import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { api } from "../api";
import { useSession } from "../auth";
import type { Fact } from "../types";
import { Button, Empty, ErrorText, Field, Loading, PageTitle } from "../ui";

export default function Facts() {
  const manager = useSession().user.role === "manager";
  const [editing, setEditing] = useState<Fact | "new" | null>(null);
  const queries = useQueryClient();
  const { data, error } = useQuery({ queryKey: ["facts"], queryFn: () => api<Fact[]>("facts/") });
  const remove = useMutation({
    mutationFn: (id: number) => api(`facts/${id}/`, "DELETE"),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["facts"] }),
  });
  const close = () => setEditing(null);

  return (
    <>
      <PageTitle title="Company facts">{manager && <Button onClick={() => setEditing("new")}>Add a fact</Button>}</PageTitle>
      <p className="-mt-3 mb-6 max-w-2xl text-soft">
        Draft replies take prices and details only from here. {manager ? "Keep them correct and up to date." : "Only a manager can change them."}
      </p>
      <ErrorText error={error ?? remove.error} />
      {editing === "new" && <FactForm onClose={close} />}
      {!data ? !error && <Loading /> : !data.length && editing !== "new" ? (
        <Empty title="No facts yet">Add your prices, timings and common answers. Until then, drafts can't give details.</Empty>
      ) : (
        <ul className="space-y-3">
          {data.map((fact) => (
            <li key={fact.id}>
              {editing !== "new" && editing?.id === fact.id ? <FactForm fact={fact} onClose={close} /> : (
                <div className="card flex flex-wrap items-start justify-between gap-3 p-5">
                  <div className="min-w-60 flex-1"><h2 className="text-lg">{fact.title}</h2><p className="mt-1 whitespace-pre-wrap text-soft">{fact.content}</p></div>
                  {manager && (
                    <div className="flex">
                      <Button look="quiet" className="!px-3" onClick={() => setEditing(fact)}>Edit</Button>
                      <Button look="danger" className="!px-3" onClick={() => confirm(`Delete "${fact.title}"?`) && remove.mutate(fact.id)}>Delete</Button>
                    </div>
                  )}
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

function FactForm({ fact, onClose }: { fact?: Fact; onClose: () => void }) {
  const queries = useQueryClient();
  const save = useMutation({
    mutationFn: (data: unknown) => api(fact ? `facts/${fact.id}/` : "facts/", fact ? "PATCH" : "POST", data),
    onSuccess: () => { queries.invalidateQueries({ queryKey: ["facts"] }); onClose(); },
  });
  return (
    <form className="card mb-3 space-y-4 p-5" onSubmit={(event) => { event.preventDefault(); save.mutate(Object.fromEntries(new FormData(event.currentTarget))); }}>
      <Field label="Title"><input className="field" name="title" maxLength={120} defaultValue={fact?.title} placeholder="Python course" required autoFocus /></Field>
      <Field label="Details"><textarea className="field min-h-24" name="content" maxLength={2000} defaultValue={fact?.content} placeholder="8 weeks, Rs 12,000 per person, starts every month." required /></Field>
      <ErrorText error={save.error} />
      <div className="flex gap-2"><Button type="submit" disabled={save.isPending}>Save fact</Button><Button look="quiet" onClick={onClose}>Cancel</Button></div>
    </form>
  );
}
