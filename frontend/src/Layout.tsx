import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, BookOpen, Gauge, Inbox, LogOut, MessageCircleQuestion, Settings, Sun } from "lucide-react";
import { useState } from "react";
import { Link, Navigate, NavLink, Outlet } from "react-router";
import { api } from "./api";
import { useAuth } from "./auth";
import type { Reminder } from "./types";
import { Button, Loading, Logo } from "./ui";

const LINKS = [
  ["/today", "Today", Sun],
  ["/leads", "Leads", Inbox],
  ["/assistant", "Ask LeadFlow", MessageCircleQuestion],
  ["/facts", "Company facts", BookOpen],
  ["/quality", "AI quality", Gauge],
  ["/settings", "Settings", Settings],
] as const;

export default function Layout() {
  const { session, loading, logOut } = useAuth();
  if (loading) return <Loading />;
  if (!session) return <Navigate to="/login" replace />;
  const { user, company } = session;

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[15rem_1fr]">
      <aside className="bg-side text-surface lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col">
        <div className="flex items-center justify-between px-5 pt-5">
          <Link to="/today"><Logo /></Link>
          <span className="flex items-center lg:hidden">
            <Reminders />
            <Button look="side" onClick={logOut} aria-label="Log out"><LogOut size={18} /></Button>
          </span>
        </div>
        <nav className="grid grid-cols-3 gap-1 p-3 sm:grid-cols-6 lg:flex lg:flex-col" aria-label="Main">
          {LINKS.map(([to, label, Icon]) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `flex min-h-14 flex-col items-center justify-center gap-1 rounded-lg px-1 text-sm whitespace-nowrap max-[359px]:text-xs lg:min-h-10 lg:flex-row lg:justify-start lg:gap-2.5 lg:px-3 lg:text-base ${isActive ? "bg-brand font-semibold text-surface" : "text-side-text hover:bg-side-line"}`
              }
            >
              <Icon size={18} aria-hidden /> {label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto hidden border-t border-side-line p-5 lg:block">
          <p className="font-medium">{user.name}</p>
          <p className="text-sm text-side-text">{company.name}</p>
          <div className="mt-3 -ml-3 flex items-center">
            <Button look="side" onClick={logOut} className="!px-3"><LogOut size={16} /> Log out</Button>
            <Reminders up />
          </div>
        </div>
      </aside>
      <main className="mx-auto w-full max-w-5xl px-4 py-8 sm:px-8">
        {company.is_demo && (
          <p className="mb-6 rounded-lg bg-warm-soft px-4 py-2 text-warm">
            This is your private demo with made-up customers. It is deleted after a day, and no real email is sent.
          </p>
        )}
        <Outlet />
      </main>
    </div>
  );
}

function Reminders({ up = false }: { up?: boolean }) {
  const [open, setOpen] = useState(false);
  const queries = useQueryClient();
  const { data = [] } = useQuery({
    queryKey: ["reminders"],
    queryFn: () => api<Reminder[]>("reminders/"),
    refetchInterval: 60_000,
  });
  const markRead = useMutation({
    mutationFn: (id?: number) => api("reminders/", "POST", { id }),
    onSuccess: () => queries.invalidateQueries({ queryKey: ["reminders"] }),
  });

  return (
    <div className="relative" onKeyDown={(event) => event.key === "Escape" && setOpen(false)}>
      <Button look="side" className="relative !px-3" aria-expanded={open} aria-label={`Reminders: ${data.length} unread`} onClick={() => setOpen(!open)}>
        <Bell size={18} />
        {data.length > 0 && (
          <span className="absolute top-0.5 right-0.5 grid size-5 place-items-center rounded-full bg-late text-xs text-white">{data.length}</span>
        )}
      </Button>
      {open && (
        <div className={`card absolute z-20 text-ink w-72 p-2 shadow-lg ${up ? "bottom-12 left-0" : "top-12 right-0"}`}>
          {data.length === 0 ? <p className="p-3 text-soft">No reminders. You're up to date.</p> : (
            <>
              <ul className="max-h-80 overflow-y-auto">
                {data.map((item) => (
                  <li key={item.id}>
                    <Link
                      to={`/leads/${item.lead}`}
                      onClick={() => { markRead.mutate(item.id); setOpen(false); }}
                      className="block rounded-lg p-3 hover:bg-page"
                    >{item.text}</Link>
                  </li>
                ))}
              </ul>
              <Button look="quiet" className="w-full" onClick={() => markRead.mutate(undefined)}>Mark all as read</Button>
            </>
          )}
        </div>
      )}
    </div>
  );
}
