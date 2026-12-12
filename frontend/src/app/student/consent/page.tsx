"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { PortalShell } from "@/components/PortalShell";
import { useAuth } from "@/context/AuthContext";
import { apiFetch, parseApiError } from "@/lib/auth-client";

interface ConsentPolicy {
  purpose: string;
  required: boolean;
  version: string;
  text: string;
  text_sha256: string;
}

interface ConsentHistoryRow {
  id: string;
  purpose: string;
  granted: boolean;
  policy_version: string;
  policy_text_sha256: string;
  recorded_at: string;
}

interface ConsentStatePayload {
  policies: Record<string, ConsentPolicy>;
  current_status: Record<string, boolean>;
  missing_required: string[];
  history: ConsentHistoryRow[];
}

export default function ConsentPage() {
  const { status } = useAuth();
  const [state, setState] = useState<ConsentStatePayload | null>(null);
  const [error, setError] = useState("");
  const [busyPurpose, setBusyPurpose] = useState<string | null>(null);

  const loadConsentState = useCallback(async () => {
    try {
      const res = await apiFetch("/api/v1/student/consent", { method: "GET" });
      if (!res.ok) throw await parseApiError(res);
      setState((await res.json()) as ConsentStatePayload);
      setError("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not load consent status.");
    }
  }, []);

  useEffect(() => {
    if (status === "authenticated") {
      void loadConsentState();
    }
  }, [status, loadConsentState]);

  async function toggleConsent(purpose: string, granted: boolean) {
    setBusyPurpose(purpose);
    setError("");
    try {
      const res = await apiFetch("/api/v1/student/consent", {
        method: "POST",
        body: JSON.stringify({ purpose, granted }),
      });
      if (!res.ok) throw await parseApiError(res);
      await loadConsentState();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update consent.");
    } finally {
      setBusyPurpose(null);
    }
  }

  return (
    <PortalShell title="Privacy & Consent" allowedRoles={["student"]} simulated={false}>
      {error && (
        <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </p>
      )}

      {!state ? (
        <p className="text-sm text-slate-600">Loading consent policies...</p>
      ) : (
        <div className="space-y-6">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <h2 className="text-base font-semibold text-slate-900">Onboarding Privacy Controls</h2>
                <p className="text-xs text-slate-600">
                  Consent actions are append-only (`policy_version` + `policy_text_sha256` recorded). Withdrawing
                  required consent blocks dashboard features without deleting your data.
                </p>
              </div>
              {state.missing_required.length === 0 ? (
                <Link
                  href="/student/dashboard"
                  className="rounded-lg bg-emerald-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-emerald-800"
                >
                  Open Student Dashboard →
                </Link>
              ) : (
                <span className="rounded-lg bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800 ring-1 ring-amber-200">
                  Required consent pending: {state.missing_required.join(", ")}
                </span>
              )}
            </div>

            <div className="mt-5 grid gap-4 md:grid-cols-2">
              {Object.values(state.policies).map((policy) => {
                const active = Boolean(state.current_status[policy.purpose]);
                return (
                  <article key={policy.purpose} className="rounded-lg border border-slate-200 p-4">
                    <div className="flex items-center justify-between gap-2">
                      <h3 className="text-sm font-semibold text-slate-900">{policy.purpose}</h3>
                      <span
                        className={`rounded px-2 py-0.5 text-[11px] font-semibold ${
                          policy.required
                            ? "bg-blue-50 text-blue-800 ring-1 ring-blue-200"
                            : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {policy.required ? "Required" : "Optional"}
                      </span>
                    </div>
                    <p className="mt-2 text-xs text-slate-600">{policy.text}</p>
                    <p className="mt-2 font-mono text-[11px] text-slate-500">
                      {policy.version} · sha256: {policy.text_sha256.slice(0, 16)}…
                    </p>
                    <div className="mt-4 flex items-center justify-between">
                      <span className="text-xs font-medium text-slate-700">
                        Status:{" "}
                        <span className={active ? "text-emerald-700" : "text-slate-600"}>
                          {active ? "Granted" : "Not granted"}
                        </span>
                      </span>
                      <div className="flex gap-2">
                        <button
                          type="button"
                          disabled={busyPurpose === policy.purpose || active}
                          onClick={() => void toggleConsent(policy.purpose, true)}
                          className="rounded-md bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-800 disabled:opacity-50"
                        >
                          Accept
                        </button>
                        <button
                          type="button"
                          disabled={busyPurpose === policy.purpose || !active}
                          onClick={() => void toggleConsent(policy.purpose, false)}
                          className="rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50"
                        >
                          Withdraw
                        </button>
                      </div>
                    </div>
                  </article>
                );
              })}
            </div>
          </div>

          <section className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
            <h2 className="text-sm font-semibold text-slate-900">Append-Only Consent Audit History</h2>
            {state.history.length === 0 ? (
              <p className="mt-2 text-xs text-slate-500">No consent events recorded yet.</p>
            ) : (
              <ul className="mt-3 divide-y divide-slate-100 text-xs">
                {state.history.map((row) => (
                  <li key={row.id} className="flex flex-wrap items-center justify-between gap-2 py-2">
                    <span>
                      <span className="font-semibold text-slate-900">{row.purpose}</span> —{" "}
                      <span className={row.granted ? "text-emerald-700" : "text-amber-700"}>
                        {row.granted ? "granted" : "withdrawn"}
                      </span>
                    </span>
                    <span className="font-mono text-[11px] text-slate-500">
                      {row.policy_version} · {row.policy_text_sha256.slice(0, 12)}… · {row.recorded_at}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}
    </PortalShell>
  );
}
