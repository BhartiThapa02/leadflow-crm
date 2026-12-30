import { useMutation } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router";
import { api } from "../api";
import type { Answer } from "../types";
import { Button, ErrorText, PageTitle } from "../ui";

const IDEAS = ["Which urgent leads has nobody contacted?", "How many leads did we win and lose?", "Who asked about weekend classes?"];
const DID: Record<string, string> = { find_leads: "searched your leads", count_leads: "counted your leads" };

export default function Assistant() {
  const [question, setQuestion] = useState("");
  const [asked, setAsked] = useState("");
  const send = useMutation({ mutationFn: (text: string) => api<Answer>("assistant/", "POST", { question: text }) });
  const ask = (text: string) => { setQuestion(""); setAsked(text); send.mutate(text); };
  const steps = [...new Set(send.data?.functions_used)].map((name) => DID[name] ?? name);

  return (
    <>
      <PageTitle title="Ask LeadFlow" />
      <form className="flex gap-2" onSubmit={(event) => { event.preventDefault(); if (question.trim()) ask(question.trim()); }}>
        <input className="field" aria-label="Your question" placeholder="Ask about your leads" maxLength={500} value={question} onChange={(event) => setQuestion(event.target.value)} />
        <Button type="submit" disabled={send.isPending || !question.trim()}>Ask</Button>
      </form>
      <div className="mt-3 flex flex-wrap gap-2">
        {IDEAS.map((idea) => <Button key={idea} look="plain" className="!whitespace-normal text-left" disabled={send.isPending} onClick={() => ask(idea)}>{idea}</Button>)}
      </div>
      {asked && (
        <section className="card mt-6 p-6" aria-live="polite">
          <h2 className="text-xl">{asked}</h2>
          <div className="mt-3">
            {send.isPending && <p className="text-soft">Looking through your leads…</p>}
            <ErrorText error={send.error} />
            {send.data && !send.isPending && (
              <>
                <p className="text-lg whitespace-pre-wrap">{send.data.answer}</p>
                {send.data.leads.length > 0 && (
                  <p className="mt-4 flex flex-wrap gap-x-4 gap-y-2">
                    {send.data.leads.map((lead) => <Link key={lead.id} className="font-medium text-brand underline" to={`/leads/${lead.id}`}>{lead.name}</Link>)}
                  </p>
                )}
                <p className="mt-4 text-sm text-soft">{steps.length ? `The AI ${steps.join(" and ")} to answer this.` : "The AI answered without looking at your leads."} It can read, but it can't change anything.</p>
              </>
            )}
          </div>
        </section>
      )}
    </>
  );
}
