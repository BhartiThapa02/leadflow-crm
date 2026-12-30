import { useMutation } from "@tanstack/react-query";
import type { FormEvent, ReactNode } from "react";
import { Link, Navigate } from "react-router";
import { useAuth } from "../auth";
import { Button, ErrorText, Field, Logo } from "../ui";

function AuthForm({ path, title, button, children }: { path: "login" | "register"; title: string; button: string; children: ReactNode }) {
  const { session, logIn } = useAuth();
  const send = useMutation({ mutationFn: (data: unknown) => logIn(path, data) });
  if (session) return <Navigate to="/today" replace />;
  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    send.mutate(Object.fromEntries(new FormData(event.currentTarget)));
  };
  return (
    <main className="mx-auto max-w-md px-4 py-12">
      <Link to="/"><Logo /></Link>
      <form onSubmit={submit} className="card mt-8 space-y-4 p-6">
        <h1 className="text-2xl">{title}</h1>
        {children}
        <ErrorText error={send.error} />
        <Button type="submit" className="w-full" disabled={send.isPending}>{send.isPending ? "Please wait…" : button}</Button>
      </form>
    </main>
  );
}

export function LogIn() {
  return (
    <>
      <AuthForm path="login" title="Log in" button="Log in">
        <Field label="Email"><input className="field" name="email" type="email" autoComplete="email" required /></Field>
        <Field label="Password"><input className="field" name="password" type="password" autoComplete="current-password" required /></Field>
      </AuthForm>
      <p className="-mt-6 text-center">New here? <Link className="font-medium text-brand underline" to="/signup">Create an account</Link></p>
    </>
  );
}

export function SignUp() {
  return (
    <>
      <AuthForm path="register" title="Create your company account" button="Create account">
        <Field label="Company name"><input className="field" name="company" maxLength={120} autoComplete="organization" required /></Field>
        <Field label="Your name"><input className="field" name="name" maxLength={150} autoComplete="name" required /></Field>
        <Field label="Email"><input className="field" name="email" type="email" autoComplete="email" required /></Field>
        <Field label="Password" hint="At least 8 characters, and not a common password.">
          <input className="field" name="password" type="password" minLength={8} autoComplete="new-password" required />
        </Field>
      </AuthForm>
      <p className="-mt-6 text-center">Have an account? <Link className="font-medium text-brand underline" to="/login">Log in</Link></p>
    </>
  );
}
