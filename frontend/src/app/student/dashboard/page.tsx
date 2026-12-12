"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { PortalShell } from "@/components/PortalShell";
import { useAuth } from "@/context/AuthContext";
import { ApiError, apiFetch, parseApiError } from "@/lib/auth-client";

interface StudentDashboardData {
  simulated: boolean;
  user_id: string;
  tenant_id: string;
  role: string;
  dashboard: string;
}

interface AiProviderStatus {
  provider: string;
  simulated: boolean;
  ollama_enabled: boolean;
  hosted_enabled: boolean;
  task_types: string[];
}

export default function StudentDashboardPage() {
  const { status } = useAuth();
  const router = useRouter();
  const [data, setData] = useState<StudentDashboardData | null>(null);
  const [aiStatus, setAiStatus] = useState<AiProviderStatus | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (status !== "authenticated") return;
    let active = true;

    (async () => {
      try {
        const res = await apiFetch("/api/v1/student/dashboard", { method: "GET" });
        if (!res.ok) {
          const apiErr = await parseApiError(res);
          if (apiErr.status === 403 && apiErr.code === "CONSENT_REQUIRED") {
            router.replace("/student/consent");
            return;
          }
          throw apiErr;
        }
        const dashJson = (await res.json()) as StudentDashboardData;

        const aiRes = await apiFetch("/api/v1/ai/provider-status", { method: "GET" });
        const aiJson = aiRes.ok ? ((await aiRes.json()) as AiProviderStatus) : null;

        if (!active) return;
        setData(dashJson);
        setAiStatus(aiJson);
      } catch (err) {
        if (!active) return;
        setError(err instanceof ApiError ? err.message : "Could not load student dashboard.");
      }
    })();

    return () => {
      active = false;
    };
  }, [status, router]);

  return (
    <PortalShell title="Student Portal" allowedRoles={["student"]} simulated>
      {error && (
        <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </p>
      )}

      {!data ? (
        <p className="text-sm text-slate-600">Loading student portal shell...</p>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-900">Data Analyst Track</h2>
              <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
                SIMULATED
              </span>
            </div>
            <p className="mt-2 text-xs text-slate-600">
              Consent gate verified cleanly. Phase 2 skill graph, deterministic 25-minute daily plan, and baseline
              diagnostic plug into this workspace next.
            </p>
            <div className="mt-4">
              <Link
                href="/student/consent"
                className="text-xs font-semibold text-blue-700 hover:underline"
              >
                Manage DPDP Privacy &amp; Consent Settings →
              </Link>
            </div>
          </section>

          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold text-slate-900">AI Provider Status</h2>
              <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                {aiStatus?.simulated ? "SIMULATED" : "ACTIVE"}
              </span>
            </div>
            <p className="mt-2 text-xs text-slate-600">
              Active provider: <span className="font-mono font-semibold">{aiStatus?.provider ?? "mock"}</span> ·
              Ollama: <span className="font-mono">{String(aiStatus?.ollama_enabled ?? false)}</span> · Hosted:{" "}
              <span className="font-mono">{String(aiStatus?.hosted_enabled ?? false)}</span>
            </p>
          </section>
        </div>
      )}
    </PortalShell>
  );
}
