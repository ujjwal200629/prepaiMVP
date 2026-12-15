"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { getApiBaseUrl } from "@/lib/auth-client";

interface HealthStatus {
  status: string;
  db_connected?: boolean;
  db_role?: string;
  pgvector_status?: string;
  outbox_worker_status?: string;
}

export default function HomePage() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [apiState, setApiState] = useState<"checking" | "online" | "offline">("checking");

  useEffect(() => {
    const baseUrl = getApiBaseUrl();
    let active = true;

    fetch(`${baseUrl}/api/v1/health`)
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return (await res.json()) as HealthStatus;
      })
      .then((data) => {
        if (!active) return;
        setHealth(data);
        setApiState("online");
      })
      .catch(() => {
        if (!active) return;
        setApiState("offline");
      });

    return () => {
      active = false;
    };
  }, []);

  const portals = [
    {
      name: "Student Portal",
      href: "/student/dashboard",
      description: "25-minute daily roadmap, consent controls, skill evidence badges, and SQL practice.",
      phase: "SIMULATED Shell (Slice 1.4)",
    },
    {
      name: "University Portal",
      href: "/university/dashboard",
      description: "Tenant-scoped readiness distribution, at-risk detection, and cohort analytics.",
      phase: "SIMULATED Shell (Slice 1.4)",
    },
    {
      name: "Super Admin Portal",
      href: "/admin/tenants",
      description: "Tenant onboarding, curated notes & question review, and AI budget guardrails.",
      phase: "SIMULATED Shell (Slice 1.4)",
    },
  ];

  return (
    <main className="mx-auto max-w-5xl px-4 py-10 sm:px-6 lg:px-8">
      <header className="mb-8 flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 pb-6">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">PrepAI</h1>
            <span className="inline-flex items-center rounded-full border border-amber-300 bg-amber-50 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
              SIMULATED SHELL
            </span>
          </div>
          <p className="mt-1 text-sm text-slate-600">
            MVP Track: <span className="font-medium text-slate-900">Data Analyst</span> (Excel, SQL, Python basics, BI)
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="rounded-lg border border-slate-200 bg-white px-4 py-2 text-xs text-slate-700 shadow-xs">
            API Status:{" "}
            <span className="font-semibold text-slate-900">
              {apiState === "online" && health
                ? `${health.status.toUpperCase()}${health.db_role ? ` (${health.db_role})` : ""}`
                : apiState === "checking"
                  ? "Checking..."
                  : "Offline (start FastAPI on 127.0.0.1:8000)"}
            </span>
          </div>
          <Link
            href="/preview"
            className="rounded-lg border border-indigo-300 bg-indigo-50 px-3.5 py-2 text-xs font-semibold text-indigo-800 hover:bg-indigo-100"
          >
            Concept Preview
          </Link>
          <Link
            href="/login"
            className="rounded-lg bg-blue-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-blue-800"
          >
            Sign in
          </Link>
          <Link
            href="/register"
            className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Register
          </Link>
        </div>
      </header>

      <section aria-label="Onboarding links" className="mb-6 flex flex-wrap gap-3 text-xs">
        <Link href="/login" className="rounded-md bg-white px-3 py-1.5 font-medium text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50">
          Login
        </Link>
        <Link href="/register" className="rounded-md bg-white px-3 py-1.5 font-medium text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50">
          Student Register
        </Link>
        <Link href="/verify-otp" className="rounded-md bg-white px-3 py-1.5 font-medium text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50">
          Verify Email OTP
        </Link>
        <Link href="/student/consent" className="rounded-md bg-white px-3 py-1.5 font-medium text-slate-700 ring-1 ring-slate-200 hover:bg-slate-50">
          Consent Settings
        </Link>
      </section>

      <section aria-label="Portals" className="grid gap-4 md:grid-cols-3">
        {portals.map((portal) => (
          <Link
            key={portal.name}
            href={portal.href}
            className="flex flex-col justify-between rounded-xl border border-slate-200 bg-white p-5 shadow-xs transition hover:border-blue-300"
          >
            <div>
              <div className="flex items-center justify-between gap-2">
                <h2 className="text-base font-semibold text-slate-900">{portal.name}</h2>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                  SIMULATED
                </span>
              </div>
              <p className="mt-2 text-sm text-slate-600">{portal.description}</p>
            </div>
            <p className="mt-4 text-xs font-medium text-blue-700">{portal.phase} →</p>
          </Link>
        ))}
      </section>
    </main>
  );
}
