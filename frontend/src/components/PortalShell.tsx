"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { useAuth } from "@/context/AuthContext";
import type { AuthUser } from "@/lib/auth-client";

interface PortalShellProps {
  title: string;
  allowedRoles: Array<AuthUser["role"]>;
  simulated?: boolean;
  children: ReactNode;
}

export function PortalShell({
  title,
  allowedRoles,
  simulated = true,
  children,
}: PortalShellProps) {
  const { status, user, logout, refreshSession } = useAuth();
  const router = useRouter();
  const [refreshNote, setRefreshNote] = useState<string>("");

  const roleAllowed = Boolean(user && allowedRoles.includes(user.role));

  useEffect(() => {
    if (status === "unauthenticated") {
      router.replace("/login");
    }
  }, [status, router]);

  if (status === "loading") {
    return (
      <main className="mx-auto max-w-5xl px-4 py-10">
        <p className="text-sm text-slate-600">Restoring session...</p>
      </main>
    );
  }

  if (!user) {
    return null;
  }

  if (!roleAllowed) {
    return (
      <main className="mx-auto max-w-2xl px-4 py-12">
        <div className="rounded-xl border border-red-200 bg-white p-6 shadow-xs">
          <h1 className="text-lg font-semibold text-slate-900">Access Restricted</h1>
          <p className="mt-2 text-sm text-slate-600">
            Signed in role <code className="rounded bg-slate-100 px-1.5 py-0.5">{user.role}</code> cannot open{" "}
            {title}.
          </p>
          <div className="mt-4 flex gap-3">
            <Link href="/" className="text-sm font-medium text-blue-700 hover:underline">
              Back to Home
            </Link>
            <button
              type="button"
              onClick={async () => {
                await logout();
                router.push("/login");
              }}
              className="text-sm font-medium text-slate-700 hover:underline"
            >
              Sign out
            </button>
          </div>
        </div>
      </main>
    );
  }

  return (
    <main className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
      <header className="mb-6 flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <Link href="/" className="text-xs font-semibold uppercase tracking-wide text-blue-700 hover:underline">
              PrepAI
            </Link>
            <span className="text-slate-300">/</span>
            <h1 className="text-xl font-bold text-slate-900">{title}</h1>
            {simulated && (
              <span className="inline-flex items-center rounded-full border border-amber-300 bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
                SIMULATED SHELL
              </span>
            )}
            {user.is_synthetic_demo && (
              <span className="inline-flex items-center rounded-full border border-fuchsia-300 bg-fuchsia-50 px-2.5 py-0.5 text-xs font-bold uppercase tracking-wide text-fuchsia-900">
                SYNTHETIC DEMO DATA
              </span>
            )}
          </div>
          <p className="mt-1 text-xs text-slate-600">
            Signed in as <span className="font-medium text-slate-900">{user.email}</span> ({user.role}) · Token held in
            memory only
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {refreshNote && (
            <span className="rounded bg-emerald-50 px-2 py-1 text-xs font-medium text-emerald-800">
              {refreshNote}
            </span>
          )}
          <button
            type="button"
            onClick={async () => {
              const ok = await refreshSession();
              setRefreshNote(ok ? "Session refreshed (CSRF verified)" : "Session refresh failed");
            }}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
          >
            Silent Refresh
          </button>
          <button
            type="button"
            onClick={async () => {
              await logout();
              router.push("/login");
            }}
            className="rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-800"
          >
            Sign out
          </button>
        </div>
      </header>
      {user.is_synthetic_demo && (
        <div
          role="note"
          className="mb-5 rounded-xl border-2 border-fuchsia-300 bg-fuchsia-50 px-4 py-3 text-xs text-fuchsia-950"
        >
          <p className="font-bold uppercase tracking-wide">SYNTHETIC DEMO DATA</p>
          <p className="mt-0.5">
            This isolated tenant contains synthetic development accounts (@example.test) and generated baseline results
            only. Never treat these figures as real student data.
          </p>
        </div>
      )}
      {children}
    </main>
  );
}
