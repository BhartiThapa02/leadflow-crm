import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router";
import { api } from "../api";
import type { Dashboard } from "../types";
import { Empty, ErrorText, LeadList, Loading, PageTitle } from "../ui";

// The label sits at the top and the number at the bottom, so numbers in a row always line up.
const cell = "flex flex-col justify-between bg-surface p-4 sm:p-5";

export default function Today() {
  const { data, error } = useQuery({ queryKey: ["dashboard"], queryFn: () => api<Dashboard>("dashboard/"), refetchInterval: 60_000 });
  if (error) return <ErrorText error={error} />;
  if (!data) return <Loading />;
  const { counts } = data;
  const closed = counts.won + counts.lost;
  const numbers: [string, string | number, string][] = [
    ["Not answered yet", counts.new, "/leads?status=new"],
    ["Late follow-ups", counts.late, "/leads?late=true"],
    ["Won", closed ? `${counts.won} of ${closed}` : "0", "/leads?status=won"],
  ];

  return (
    <>
      <PageTitle title="Today" />
      <dl className="card mb-8 grid grid-cols-2 gap-px overflow-hidden bg-line sm:grid-cols-4">
        {numbers.map(([label, value, to]) => (
          <Link key={label} to={to} className={`${cell} hover:bg-page`}>
            <dt className="text-sm text-soft sm:text-base">{label}</dt>
            <dd className="mt-1 text-3xl font-semibold tabular-nums">{value}</dd>
          </Link>
        ))}
        <div className={cell}>
          <dt className="text-sm text-soft sm:text-base">Average first reply</dt>
          <dd className="mt-1 text-3xl font-semibold tabular-nums">{data.average_reply_hours === null ? "–" : `${data.average_reply_hours} h`}</dd>
        </div>
      </dl>
      <h2 className="mb-3 text-xl">Contact these people first</h2>
      {data.today.length ? <LeadList leads={data.today} /> : (
        <Empty title="Everyone has a reply">
          New enquiries show up here. Share your <Link className="font-medium text-brand underline" to="/settings">enquiry form</Link> to get more.
        </Empty>
      )}
      {data.today_total > data.today.length && (
        <p className="mt-3 text-soft">Showing {data.today.length} of {data.today_total}. <Link className="font-medium text-brand underline" to="/leads?status=new">See all new leads</Link></p>
      )}
    </>
  );
}
