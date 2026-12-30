import { useQuery } from "@tanstack/react-query";
import { api } from "../api";
import { dateTime, readerName } from "../format";
import type { QualityRun } from "../types";
import { Empty, ErrorText, Loading, PageTitle } from "../ui";

const FIELDS = [["overall", "All fields"], ["urgency", "Urgency"], ["budget", "Budget"], ["people", "People"], ["need", "Need"]];
const show = (value: unknown) => (value === null || value === "" ? "nothing" : Array.isArray(value) ? value.join(" or ") : String(value));

export default function Quality() {
  const { data, error } = useQuery({ queryKey: ["quality"], queryFn: () => api<{ model: string; runs: QualityRun[] }>("quality/") });
  if (error) return <ErrorText error={error} />;
  if (!data) return <Loading />;
  const gemini = data.runs.some((run) => run.reader !== "rules");

  return (
    <>
      <PageTitle title="AI quality" />
      <p className="-mt-3 mb-6 max-w-2xl text-soft">
        LeadFlow reads 30 sample enquiries whose right answers are known, then counts how many fields it got right.
        Simple keyword rules take the same test, so you can see what the AI adds.
      </p>
      {!gemini && (
        <p className="mb-6 rounded-lg bg-warm-soft px-4 py-3 text-warm">
          Gemini hasn't taken the test yet. Add a key, then run <code>python manage.py check_ai_quality</code>.
        </p>
      )}
      {!data.runs.length && <Empty title="No results yet">Run <code>python manage.py check_ai_quality --reader rules</code> for the first one.</Empty>}
      <div className="grid items-start gap-6 md:grid-cols-2">
        {data.runs.map((run) => (
          <section key={run.id} className="card p-6">
            <h2 className="text-xl first-letter:uppercase">{readerName(run.reader)}</h2>
            <dl className="mt-4 space-y-3">
              {FIELDS.map(([field, label]) => (
                <div key={field} className={field === "overall" ? "font-semibold" : ""}>
                  <div className="flex justify-between"><dt>{label}</dt><dd className="tabular-nums">{run.accuracy[field]}%</dd></div>
                  <div className="mt-1 h-2 rounded-full bg-line" aria-hidden><div className="h-full rounded-full bg-brand" style={{ width: `${run.accuracy[field]}%` }} /></div>
                </div>
              ))}
            </dl>
            <p className="mt-5 text-soft">
              {run.average_ms < 1 ? "Under 1 ms" : `${run.average_ms} ms`} per enquiry. {run.cost_per_1000 ? `About $${run.cost_per_1000.toFixed(2)} for 1,000 enquiries at the paid price.` : "No cost."}
              {run.failed > 0 && ` ${run.failed} of ${run.samples} calls failed and count as wrong.`}
            </p>
            <p className="mt-1 text-sm text-soft">Tested {dateTime(run.created_at)}</p>
            {run.mistakes.length > 0 && (
              <details className="mt-4">
                <summary className="cursor-pointer font-medium text-brand">See {run.mistakes.length} mistakes</summary>
                <ul className="mt-3 max-h-96 space-y-4 overflow-y-auto">
                  {run.mistakes.map((mistake, index) => (
                    <li key={index}><p>{mistake.message}</p><p className="text-sm text-soft">{mistake.field}: expected {show(mistake.expected)}, got {show(mistake.got)}</p></li>
                  ))}
                </ul>
              </details>
            )}
          </section>
        ))}
      </div>
    </>
  );
}
