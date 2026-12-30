import { useMutation } from "@tanstack/react-query";
import { Link, Navigate, useNavigate } from "react-router";
import { useAuth } from "../auth";
import { Button, ErrorText, Loading, Logo } from "../ui";

const FIELDS = [["Need", "Python course"], ["People", "5"], ["Budget", "₹50,000"], ["Start", "Next week"]];

export default function Home() {
  const { session, loading, logIn } = useAuth();
  const go = useNavigate();
  const demo = useMutation({ mutationFn: () => logIn("demo"), onSuccess: () => go("/today") });
  if (loading) return <Loading />;
  if (session) return <Navigate to="/today" replace />;

  return (
    <div className="mx-auto max-w-6xl px-5">
      <header className="flex items-center justify-between py-6">
        <Logo />
        <Link to="/login" className="rounded-lg px-3 py-2 font-medium text-brand hover:bg-tint">Log in</Link>
      </header>
      <main className="grid items-center gap-12 py-12 lg:grid-cols-2 lg:py-20">
        <div>
          <h1 className="text-5xl leading-[1.05] sm:text-6xl">Reply before they buy from someone else</h1>
          <p className="mt-6 max-w-lg text-lg text-soft">
            LeadFlow turns every enquiry into a lead with an owner and a clock. AI reads the message
            and drafts a reply. Your team checks it before it goes out.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Button className="px-6 text-lg" disabled={demo.isPending} onClick={() => demo.mutate()}>
              {demo.isPending ? "Setting up…" : "Try the demo"}
            </Button>
            <Link to="/signup" className="inline-flex min-h-10 items-center rounded-lg border border-edge bg-surface px-6 text-lg font-medium hover:bg-page">Create an account</Link>
          </div>
          <p className="mt-3 text-soft">The demo needs no sign-up and uses made-up customers.</p>
          <div className="mt-3"><ErrorText error={demo.error} /></div>
        </div>
        <figure className="card overflow-hidden" aria-label="Example of an enquiry becoming a lead">
          <blockquote className="border-b border-line bg-tint px-6 py-5 text-lg">
            “Need a Python course for 5 staff, budget 50,000, want to start next week.”
          </blockquote>
          <dl className="grid grid-cols-2 gap-x-6 gap-y-4 px-6 py-5">
            {FIELDS.map(([name, value]) => (
              <div key={name}><dt className="text-sm text-soft">{name}</dt><dd className="text-lg font-semibold">{value}</dd></div>
            ))}
          </dl>
          <div className="border-t border-line px-6 py-5">
            <p className="flex justify-between font-medium text-late"><span>Waiting 3 h</span><span>Reply within 4 h</span></p>
            <div className="mt-2 h-2 rounded-full bg-line"><div className="h-full w-3/4 rounded-full bg-late" /></div>
          </div>
        </figure>
      </main>
    </div>
  );
}
