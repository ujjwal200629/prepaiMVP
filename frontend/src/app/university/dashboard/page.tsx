"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { PortalShell } from "@/components/PortalShell";
import { useAuth } from "@/context/AuthContext";
import { ApiError } from "@/lib/auth-client";
import {
  assignUniversityStudentsByEmail,
  createUniversityBatch,
  createUniversityDepartment,
  fetchUniversityAnalytics,
  fetchUniversityBatches,
  fetchUniversityDepartments,
  type UniversityAnalyticsResponse,
  type UniversityBatch,
  type UniversityCohortBucket,
  type UniversityDepartment,
} from "@/lib/learning-client";

const PILLAR_TITLES: Record<string, string> = {
  spreadsheets: "Spreadsheets",
  sql: "SQL",
  python_basics: "Python basics",
  bi_storytelling: "BI & Storytelling",
};

function renderCohortCompletion(bucket: UniversityCohortBucket) {
  if (bucket.suppressed) {
    return (
      <span className="inline-block rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-950">
        hidden to protect privacy
      </span>
    );
  }
  if (bucket.completion_suppressed) {
    return (
      <div className="space-y-1 text-xs">
        {bucket.total_students !== null && bucket.total_students !== undefined && (
          <p className="font-semibold text-slate-900">{bucket.total_students} enrolled</p>
        )}
        <span className="inline-block rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold text-amber-950">
          Completion count hidden to protect privacy
        </span>
      </div>
    );
  }
  const total = bucket.total_students ?? 0;
  const completed = bucket.completed_students ?? 0;
  const pct = bucket.completion_rate_pct ?? 0;
  return (
    <span className="text-xs font-semibold text-slate-900">
      {completed} of {total} completed ({pct}%)
    </span>
  );
}

export default function UniversityDashboardPage() {
  const { status, user } = useAuth();
  const isAdmin = user?.role === "university_admin";

  const [loading, setLoading] = useState(true);
  const [analytics, setAnalytics] = useState<UniversityAnalyticsResponse | null>(null);
  const [departments, setDepartments] = useState<UniversityDepartment[]>([]);
  const [batches, setBatches] = useState<UniversityBatch[]>([]);
  const [error, setError] = useState("");

  // Admin-only create department & batch form states
  const [deptCode, setDeptCode] = useState("");
  const [deptName, setDeptName] = useState("");
  const [deptError, setDeptError] = useState("");
  const [deptBusy, setDeptBusy] = useState(false);

  const [batchCode, setBatchCode] = useState("");
  const [batchLabel, setBatchLabel] = useState("");
  const [batchError, setBatchError] = useState("");
  const [batchBusy, setBatchBusy] = useState(false);

  // Admin-only narrow exact-email assignment form state (Option B)
  const [assignDeptId, setAssignDeptId] = useState("");
  const [assignBatchId, setAssignBatchId] = useState("");
  const [assignEmailsText, setAssignEmailsText] = useState("");
  const [assignBusy, setAssignBusy] = useState(false);
  const [assignError, setAssignError] = useState("");
  const [assignResultMsg, setAssignResultMsg] = useState("");

  const loadData = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    setError("");
    try {
      const [an, depts, btchs] = await Promise.all([
        fetchUniversityAnalytics(),
        fetchUniversityDepartments(),
        fetchUniversityBatches(),
      ]);
      setAnalytics(an);
      setDepartments(depts);
      setBatches(btchs);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load university aggregate analytics.");
    } finally {
      if (!silent) setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (status === "authenticated" && (user?.role === "university_admin" || user?.role === "university_staff")) {
      void loadData();
    }
  }, [status, user?.role, loadData]);

  async function handleCreateDepartment(e: FormEvent) {
    e.preventDefault();
    if (!deptCode.trim() || !deptName.trim()) {
      setDeptError("Enter both a department code and name.");
      return;
    }
    setDeptBusy(true);
    setDeptError("");
    try {
      await createUniversityDepartment({ code: deptCode.trim(), name: deptName.trim() });
      setDeptCode("");
      setDeptName("");
      await loadData(true);
    } catch (err) {
      setDeptError(err instanceof ApiError ? err.message : "Could not create department.");
    } finally {
      setDeptBusy(false);
    }
  }

  async function handleCreateBatch(e: FormEvent) {
    e.preventDefault();
    if (!batchCode.trim() || !batchLabel.trim()) {
      setBatchError("Enter both a batch code and label.");
      return;
    }
    setBatchBusy(true);
    setBatchError("");
    try {
      await createUniversityBatch({ code: batchCode.trim(), label: batchLabel.trim() });
      setBatchCode("");
      setBatchLabel("");
      await loadData(true);
    } catch (err) {
      setBatchError(err instanceof ApiError ? err.message : "Could not create batch.");
    } finally {
      setBatchBusy(false);
    }
  }

  async function handleAssignByEmail(e: FormEvent) {
    e.preventDefault();
    const parsed = assignEmailsText
      .split(/[\s,;]+/)
      .map((s) => s.trim())
      .filter(Boolean);
    if (parsed.length === 0) {
      setAssignError("Enter at least one exact institutional email.");
      return;
    }
    if (parsed.length > 200) {
      setAssignError("Maximum 200 emails per request.");
      return;
    }
    setAssignBusy(true);
    setAssignError("");
    setAssignResultMsg("");
    try {
      const res = await assignUniversityStudentsByEmail({
        emails: parsed,
        department_id: assignDeptId || null,
        batch_id: assignBatchId || null,
      });
      setAssignResultMsg(
        `Processed: ${res.assignments_applied} assignment(s) applied. (Non-existent, off-domain, or out-of-tenant emails count as 0.)`,
      );
      setAssignEmailsText("");
      await loadData(true);
    } catch (err) {
      setAssignError(err instanceof ApiError ? err.message : "Could not process cohort assignment request.");
    } finally {
      setAssignBusy(false);
    }
  }

  const hasZeroStudents = Boolean(analytics && analytics.overall.total_students === 0);

  return (
    <PortalShell
      title="University Portal"
      allowedRoles={["university_staff", "university_admin"]}
      simulated={false}
    >
      {error && (
        <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </p>
      )}

      <div className="space-y-6">
        {/* Group-summaries-only notice */}
        <section className="rounded-xl border border-blue-200 bg-blue-50 p-4 text-xs text-blue-950 sm:p-5">
          <h2 className="text-sm font-bold text-slate-900">Group summaries only</h2>
          <p className="mt-1 leading-relaxed text-slate-800">
            This portal shows cohort-level diagnostic completion and provisional pillar distributions only. Individual
            student profiles, accounts, and item answers are never displayed here.
          </p>
          <p className="mt-1.5 text-slate-700">
            Why numbers may be missing: cohorts with fewer than 5 students (or complementary cells that could reveal a
            small group by subtraction) are <span className="font-semibold">hidden to protect privacy</span>.
          </p>
        </section>

        {loading || !analytics ? (
          <p className="text-sm text-slate-600">Loading university aggregate metrics...</p>
        ) : (
          <>
            {/* Diagnostic Completion Summary */}
            <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
              <div>
                <h2 className="text-base font-bold text-slate-900">Diagnostic Completion</h2>
                <p className="mt-0.5 text-xs text-slate-600">
                  Completion denominator includes all active, email-verified students registered in your institution
                  (not only students who started a diagnostic). Students without an assigned department or batch appear
                  only in Overall Institution totals.
                </p>
              </div>

              {hasZeroStudents ? (
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-700">
                  No student diagnostic activity recorded yet. Aggregate completion summaries will appear once students
                  join this tenant (groups of 5 or more required for display).
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-4">
                    <p className="text-xs font-semibold uppercase tracking-wide text-slate-600">Overall Institution</p>
                    <div className="mt-1.5">{renderCohortCompletion(analytics.overall)}</div>
                  </div>

                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-4">
                      <h3 className="text-sm font-semibold text-slate-900">By Department</h3>
                      {analytics.by_department.length === 0 ? (
                        <p className="text-xs text-slate-600">No department completion data yet.</p>
                      ) : (
                        <ul className="space-y-2">
                          {analytics.by_department.map((dept) => (
                            <li
                              key={dept.key}
                              className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-200 bg-white px-3 py-2 text-xs"
                            >
                              <span className="font-medium text-slate-900">
                                {dept.name ?? dept.code ?? dept.key}
                              </span>
                              {renderCohortCompletion(dept)}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>

                    <div className="space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-4">
                      <h3 className="text-sm font-semibold text-slate-900">By Batch</h3>
                      {analytics.by_batch.length === 0 ? (
                        <p className="text-xs text-slate-600">No batch completion data yet.</p>
                      ) : (
                        <ul className="space-y-2">
                          {analytics.by_batch.map((batch) => (
                            <li
                              key={batch.key}
                              className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-200 bg-white px-3 py-2 text-xs"
                            >
                              <span className="font-medium text-slate-900">
                                {batch.label ?? batch.code ?? batch.key}
                              </span>
                              {renderCohortCompletion(batch)}
                            </li>
                          ))}
                        </ul>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </section>

            {/* Pillar-Level Baseline Distribution */}
            <section className="space-y-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
              <div className="flex flex-wrap items-center gap-2">
                <h2 className="text-base font-bold text-slate-900">Pillar-Level Baseline Distribution</h2>
                <span className="rounded bg-amber-100 px-2 py-0.5 text-[11px] font-semibold uppercase text-amber-900">
                  PROVISIONAL
                </span>
              </div>
              <p className="text-xs text-slate-600">
                Aggregate student distribution across provisional diagnostic bands (never an employability or readiness
                score).
              </p>

              {analytics.pillar_distribution.length === 0 ? (
                <p className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-700">
                  No pillar estimates available yet. Distribution bands appear once cohort size reaches 5+ submitted
                  diagnostics.
                </p>
              ) : (
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  {analytics.pillar_distribution.map((p) => (
                    <div key={p.pillar} className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs">
                      <h3 className="text-sm font-semibold text-slate-900">
                        {PILLAR_TITLES[p.pillar] ?? p.pillar}
                      </h3>
                      <dl className="mt-2 space-y-1.5">
                        {[
                          { key: "needs_foundation", label: "Needs foundation" },
                          { key: "developing", label: "Developing" },
                          { key: "strong_baseline", label: "Strong baseline" },
                          { key: "insufficient_items", label: "Insufficient items" },
                        ].map((band) => {
                          const val = p.band_counts[band.key];
                          return (
                            <div key={band.key} className="flex items-center justify-between gap-2">
                              <dt className="text-slate-700">{band.label}</dt>
                              <dd className="font-semibold text-slate-900">
                                {val === null || val === undefined ? (
                                  <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[11px] text-amber-950">
                                    hidden to protect privacy
                                  </span>
                                ) : (
                                  `${val} students`
                                )}
                              </dd>
                            </div>
                          );
                        })}
                      </dl>
                    </div>
                  ))}
                </div>
              )}
            </section>

            {/* Controlled Department & Batch Management (university_admin writes; university_staff read-only) */}
            <section className="space-y-4 rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-base font-bold text-slate-900">Controlled Departments &amp; Batches</h2>
                  {!isAdmin && (
                    <p className="mt-1 text-xs font-medium text-slate-700">
                      Read-only access: only a University Admin can create departments or batches.
                    </p>
                  )}
                </div>
                {isAdmin && (
                  <Link
                    href="/university/invites"
                    className="rounded-lg border border-blue-700 bg-blue-50 px-3 py-1.5 text-xs font-semibold text-blue-800 hover:bg-blue-100"
                  >
                    Manage Invites →
                  </Link>
                )}
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className="space-y-3 rounded-lg border border-slate-200 bg-slate-50 p-4">
                  <h3 className="text-sm font-semibold text-slate-900">Departments</h3>
                  {departments.length === 0 ? (
                    <p className="text-xs text-slate-600">No departments configured yet.</p>
                  ) : (
                    <ul className="space-y-1.5">
                      {departments.map((d) => (
                        <li
                          key={d.id}
                          className="flex items-center justify-between rounded border border-slate-200 bg-white px-3 py-1.5 text-xs"
                        >
                          <span className="font-semibold text-slate-900">{d.name}</span>
                          <span className="font-mono text-slate-600">{d.code}</span>
                        </li>
                      ))}
                    </ul>
                  )}

                  {isAdmin && (
                    <form onSubmit={(e) => void handleCreateDepartment(e)} className="space-y-2 border-t border-slate-200 pt-3">
                      <div>
                        <label htmlFor="dept-code" className="block text-xs font-medium text-slate-800">
                          Department code
                        </label>
                        <input
                          id="dept-code"
                          type="text"
                          value={deptCode}
                          onChange={(e) => setDeptCode(e.target.value)}
                          placeholder="e.g. CSE"
                          className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                        />
                      </div>
                      <div>
                        <label htmlFor="dept-name" className="block text-xs font-medium text-slate-800">
                          Department name
                        </label>
                        <input
                          id="dept-name"
                          type="text"
                          value={deptName}
                          onChange={(e) => setDeptName(e.target.value)}
                          placeholder="e.g. Computer Science"
                          className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                        />
                      </div>
                      {deptError && (
                        <p role="alert" className="rounded border border-red-200 bg-red-50 px-2.5 py-1.5 text-xs text-red-700">
                          {deptError}
                        </p>
                      )}
                      <button
                        type="submit"
                        disabled={deptBusy}
                        className="w-full rounded-lg bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-800 disabled:opacity-50 sm:w-auto"
                      >
                        {deptBusy ? "Creating..." : "Create department"}
                      </button>
                    </form>
                  )}
                </div>

                <div className="space-y-3 rounded-lg border border-slate-200 bg-slate-50 p-4">
                  <h3 className="text-sm font-semibold text-slate-900">Batches</h3>
                  {batches.length === 0 ? (
                    <p className="text-xs text-slate-600">No batches configured yet.</p>
                  ) : (
                    <ul className="space-y-1.5">
                      {batches.map((b) => (
                        <li
                          key={b.id}
                          className="flex items-center justify-between rounded border border-slate-200 bg-white px-3 py-1.5 text-xs"
                        >
                          <span className="font-semibold text-slate-900">{b.label}</span>
                          <span className="font-mono text-slate-600">{b.code}</span>
                        </li>
                      ))}
                    </ul>
                  )}

                  {isAdmin && (
                    <form onSubmit={(e) => void handleCreateBatch(e)} className="space-y-2 border-t border-slate-200 pt-3">
                      <div>
                        <label htmlFor="batch-code" className="block text-xs font-medium text-slate-800">
                          Batch code
                        </label>
                        <input
                          id="batch-code"
                          type="text"
                          value={batchCode}
                          onChange={(e) => setBatchCode(e.target.value)}
                          placeholder="e.g. 2027"
                          className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                        />
                      </div>
                      <div>
                        <label htmlFor="batch-label" className="block text-xs font-medium text-slate-800">
                          Batch label
                        </label>
                        <input
                          id="batch-label"
                          type="text"
                          value={batchLabel}
                          onChange={(e) => setBatchLabel(e.target.value)}
                          placeholder="e.g. Class of 2027"
                          className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                        />
                      </div>
                      {batchError && (
                        <p role="alert" className="rounded border border-red-200 bg-red-50 px-2.5 py-1.5 text-xs text-red-700">
                          {batchError}
                        </p>
                      )}
                      <button
                        type="submit"
                        disabled={batchBusy}
                        className="w-full rounded-lg bg-blue-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-blue-800 disabled:opacity-50 sm:w-auto"
                      >
                        {batchBusy ? "Creating..." : "Create batch"}
                      </button>
                    </form>
                  )}
                </div>
              </div>

              {isAdmin && (
                <form
                  onSubmit={(e) => void handleAssignByEmail(e)}
                  className="space-y-3 rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs"
                >
                  <div>
                    <h3 className="text-sm font-semibold text-slate-900">
                      Exact-Email Cohort Assignment (Registered Students Only)
                    </h3>
                    <p className="mt-0.5 text-slate-600">
                      Assign already-registered student accounts by exact institutional email (up to 200 per request).
                      User search is disabled; only the applied count is returned.
                    </p>
                  </div>

                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                    <div>
                      <label htmlFor="assign-dept" className="block font-medium text-slate-800">
                        Target department
                      </label>
                      <select
                        id="assign-dept"
                        value={assignDeptId}
                        onChange={(e) => setAssignDeptId(e.target.value)}
                        className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                      >
                        <option value="">None / keep unset</option>
                        {departments.map((d) => (
                          <option key={d.id} value={d.id}>
                            {d.name} ({d.code})
                          </option>
                        ))}
                      </select>
                    </div>
                    <div>
                      <label htmlFor="assign-batch" className="block font-medium text-slate-800">
                        Target batch
                      </label>
                      <select
                        id="assign-batch"
                        value={assignBatchId}
                        onChange={(e) => setAssignBatchId(e.target.value)}
                        className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                      >
                        <option value="">None / keep unset</option>
                        {batches.map((b) => (
                          <option key={b.id} value={b.id}>
                            {b.label} ({b.code})
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  <div>
                    <label htmlFor="assign-emails" className="block font-medium text-slate-800">
                      Registered student emails (exact, max 200)
                    </label>
                    <textarea
                      id="assign-emails"
                      rows={3}
                      value={assignEmailsText}
                      onChange={(e) => setAssignEmailsText(e.target.value)}
                      placeholder="stu1@uni.edu&#10;stu2@uni.edu"
                      className="mt-1 w-full rounded-md border border-slate-300 bg-white p-2.5 text-xs text-slate-900"
                    />
                  </div>

                  {assignError && (
                    <p role="alert" className="rounded border border-red-200 bg-red-50 px-2.5 py-1.5 text-xs text-red-700">
                      {assignError}
                    </p>
                  )}
                  {assignResultMsg && (
                    <p role="status" className="rounded border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs text-emerald-900">
                      {assignResultMsg}
                    </p>
                  )}

                  <button
                    type="submit"
                    disabled={assignBusy}
                    className="w-full rounded-lg bg-slate-900 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50 sm:w-auto"
                  >
                    {assignBusy ? "Applying..." : "Assign to cohort"}
                  </button>
                </form>
              )}

              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700">
                <p className="font-semibold text-slate-900">Privacy Notice on Cohort Assignment</p>
                <p className="mt-1">
                  User search and student directories are disabled across this portal. Administrators can attach cohorts
                  to new student invites (Option A) or assign existing accounts by exact institutional email above with
                  uniform non-enumerating count responses (Option B).
                </p>
              </div>
            </section>
          </>
        )}
      </div>
    </PortalShell>
  );
}
