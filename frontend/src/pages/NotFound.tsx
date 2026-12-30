import { Link } from "react-router";

export default function NotFound() {
  return (
    <main className="grid min-h-screen place-content-center gap-2 px-4 text-center">
      <h1 className="text-3xl">This page doesn't exist</h1>
      <Link to="/" className="font-medium text-brand underline">Go to the start page</Link>
    </main>
  );
}
