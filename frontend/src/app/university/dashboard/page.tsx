"use client";

import { useEffect, useState } from "react";
import { PortalShell } from "@/components/PortalShell";
import { useAuth } from "@/context/AuthContext";
import { ApiError, apiFetch, parseApiError } from "@/lib/auth-client";

interface UniversityOverviewPayload {
  simulated: boolean;
  tenant_id: string;
  role: string;
  readiness_summary: string;
}

export default function UniversityDashboardPage() {
  const { status } = useAuth();
  const [data, setData] = useState<UniversityOverviewPayload | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (status !== "authenticated") return;
    let active = true;
    (async () => {
      try {
        const res = await apiFetch("/api/v1/university/overview", { method: "GET" });
        if (!res.ok) throw await parseApiError(res);
        const payload = (await res.json()) as UniversityOverviewPayload;
        if (active) setData(payload);
      } catch (err) {
        if (active) setError(err instanceof ApiError ? err.message : "Could not load university overview.");
      }
    })();
    return () => {
      active = false;
    };
  }, [status]);

  return (
    <PortalShell
      title="University Portal"
      allowedRoles={["university_staff", "university_admin"]}
      simulated
    >
      {error && (
        <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </p>
      )}
      {!data ? (
        <p className="text-sm text-slate-600">Loading university portal shell...</p>
      ) : (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-slate-900">Tenant Cohort Overview</h2>
            <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
              SIMULATED
            </span>
          </div>
          <p className="mt-2 text-xs text-slate-600">
            Tenant ID: <span className="font-mono">{data.tenant_id}</span> · Shell Status:{" "}
            <span className="font-mono">{data.readiness_summary}</span>
          </p>
          <p className="mt-2 text-xs text-slate-500">
            Cohort readiness distributions, at-risk detection, and accreditation exports expand in Phase 6 over verified
            student evidence.
          </p>
        </div>
      )}
    </PortalShell>
  );
}
