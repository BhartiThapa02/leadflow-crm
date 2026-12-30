import { useMutation, useQuery } from "@tanstack/react-query";
import { useParams } from "react-router";
import { api } from "../api";
import { Button, ErrorText, Field, Loading } from "../ui";
import NotFound from "./NotFound";

/** The public form that customers fill in. */
export default function Enquiry() {
  const { formKey } = useParams();
  const page = useQuery({ queryKey: ["enquiry", formKey], queryFn: () => api<{ company: string }>(`enquiry/${formKey}/`) });
  const send = useMutation({ mutationFn: (data: unknown) => api<{ message: string }>(`enquiry/${formKey}/`, "POST", data) });
  if (page.isPending) return <Loading />;
  if (page.isError) return <NotFound />;

  return (
    <main className="mx-auto max-w-lg px-4 py-12">
      <h1 className="text-3xl">Contact {page.data.company}</h1>
      {send.isSuccess ? (
        <p role="status" className="card mt-6 bg-tint p-6 text-lg">{send.data.message}</p>
      ) : (
        <form
          className="card mt-6 space-y-4 p-6"
          onSubmit={(event) => { event.preventDefault(); send.mutate(Object.fromEntries(new FormData(event.currentTarget))); }}
        >
          <Field label="Your name"><input className="field" name="name" maxLength={120} autoComplete="name" required /></Field>
          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Email"><input className="field" name="email" type="email" autoComplete="email" /></Field>
            <Field label="Phone"><input className="field" name="phone" type="tel" maxLength={30} autoComplete="tel" /></Field>
          </div>
          <Field label="How can we help?" hint="Tell us what you need, your budget and when you want to start.">
            <textarea className="field min-h-32" name="message" minLength={5} maxLength={4000} required />
          </Field>
          {/* A trap for spam bots. People can't see it. */}
          <div className="hidden" aria-hidden><input name="website" tabIndex={-1} autoComplete="off" /></div>
          <ErrorText error={send.error} />
          <Button type="submit" className="w-full" disabled={send.isPending}>{send.isPending ? "Sending…" : "Send enquiry"}</Button>
        </form>
      )}
    </main>
  );
}
