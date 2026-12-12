"use client";

import { useEffect, useState } from "react";
import { PortalShell } from "@/components/PortalShell";
import { useAuth } from "@/context/AuthContext";
import { ApiError, apiFetch, parseApiError } from "@/lib/auth-client";

interface TenantRow {
  id: string;
  slug: string;
  name: string;
  status: string;
  is_platform: boolean;
}

interface AiProviderStatus {
  provider: string;
  simulated: boolean;
  ollama_enabled: boolean;
  hosted_enabled: boolean;
}

interface AdminTenantsPayload {
  simulated: boolean;
  actor_id: string;
  role: string;
  db_role: string;
  tenants: TenantRow[];
}

export default function AdminTenantsPage() {
  const { status } = useAuth();
  const [data, setData] = useState<AdminTenantsPayload | null>(null);
  const [aiStatus, setAiStatus] = useState<AiProviderStatus | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (status !== "authenticated") return;
    let active = true;
    (async () => {
      try {
        const [res, aiRes] = await Promise.all([
          apiFetch("/api/v1/admin/tenants", { method: "GET" }),
          apiFetch("/api/v1/ai/provider-status", { method: "GET" }),
        ]);
        if (!res.ok) throw await parseApiError(res);
        const payload = (await res.json()) as AdminTenantsPayload;
        const aiPayload = aiRes.ok ? ((await aiRes.json()) as AiProviderStatus) : null;
        if (active) {
          setData(payload);
          setAiStatus(aiPayload);
        }
      } catch (err) {
        if (active) setError(err instanceof ApiError ? err.message : "Could not load platform tenants.");
      }
    })();
    return () => {
      active = false;
    };
  }, [status]);

  return (
    <PortalShell title="Super Admin Portal" allowedRoles={["super_admin"]} simulated>
      {error && (
        <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </p>
      )}
      {!data ? (
        <p className="text-sm text-slate-600">Loading platform tenant directory...</p>
      ) : (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-base font-semibold text-slate-900">Audited Tenant Directory</h2>
              <p className="text-xs text-slate-600">
                Queried via DB role <code className="rounded bg-slate-100 px-1">{data.db_role}</code> with mandatory
                platform audit logging.
              </p>
            </div>
            <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
              SIMULATED OPS SHELL
            </span>
          </div>

          <ul className="mt-4 divide-y divide-slate-100 text-xs">
            {data.tenants.map((tenant) => (
              <li key={tenant.id} className="flex items-center justify-between py-2.5">
                <div>
                  <span className="font-semibold text-slate-900">{tenant.name}</span>{" "}
                  <span className="font-mono text-slate-500">({tenant.slug})</span>
                </div>
                <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-700">
                  {tenant.is_platform ? "platform" : tenant.status}
                </span>
              </li>
            ))}
          </ul>

          {aiStatus && (
            <section className="mt-5 rounded-lg border border-slate-200 bg-slate-50 p-4">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-slate-900">AI Provider Status</h3>
                <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-800">
                  {aiStatus.simulated ? "SIMULATED" : "ACTIVE"}
                </span>
              </div>
              <p className="mt-1 text-xs text-slate-600">
                Provider: <span className="font-mono font-semibold">{aiStatus.provider}</span> · Ollama:{" "}
                <span className="font-mono">{String(aiStatus.ollama_enabled)}</span> · Hosted:{" "}
                <span className="font-mono">{String(aiStatus.hosted_enabled)}</span>
              </p>
            </section>
          )}
        </div>
      )}
    </PortalShell>
  );
}
