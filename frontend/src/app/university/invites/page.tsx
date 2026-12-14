"use client";

import Link from "next/link";
import { FormEvent, useCallback, useEffect, useState } from "react";
import { PortalShell } from "@/components/PortalShell";
import { useAuth } from "@/context/AuthContext";
import { ApiError } from "@/lib/auth-client";
import {
  createAdminInvite,
  fetchAdminInvites,
  fetchUniversityBatches,
  fetchUniversityDepartments,
  revokeAdminInvite,
  type AdminInviteCounts,
  type AdminPendingInvite,
  type UniversityBatch,
  type UniversityDepartment,
} from "@/lib/learning-client";

export default function UniversityInvitesPage() {
  const { status, user } = useAuth();
  const isAdmin = user?.role === "university_admin";

  const [loading, setLoading] = useState(true);
  const [counts, setCounts] = useState<AdminInviteCounts>({
    pending: 0,
    accepted: 0,
    revoked: 0,
    expired: 0,
  });
  const [pendingInvites, setPendingInvites] = useState<AdminPendingInvite[]>([]);
  const [departments, setDepartments] = useState<UniversityDepartment[]>([]);
  const [batches, setBatches] = useState<UniversityBatch[]>([]);
  const [pageError, setPageError] = useState("");

  const [email, setEmail] = useState("");
  const [role, setRole] = useState<"student" | "university_staff" | "university_admin">("student");
  const [departmentId, setDepartmentId] = useState("");
  const [batchId, setBatchId] = useState("");
  const [sendBusy, setSendBusy] = useState(false);
  const [sendError, setSendError] = useState("");
  const [sendStatus, setSendStatus] = useState("");
  const [revokingId, setRevokingId] = useState<string | null>(null);

  const loadInvites = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    setPageError("");
    try {
      const [invRes, depts, btchs] = await Promise.all([
        fetchAdminInvites(),
        fetchUniversityDepartments(),
        fetchUniversityBatches(),
      ]);
      setCounts(invRes.counts);
      setPendingInvites(invRes.invites);
      setDepartments(depts);
      setBatches(btchs);
    } catch (err) {
      setPageError(err instanceof ApiError ? err.message : "Could not load invite status.");
    } finally {
      if (!silent) setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (status === "authenticated" && isAdmin) {
      void loadInvites();
    }
  }, [status, isAdmin, loadInvites]);

  async function handleSendInvite(e: FormEvent) {
    e.preventDefault();
    const cleanEmail = email.trim();
    if (!cleanEmail) {
      setSendError("Enter a valid institutional email address.");
      return;
    }
    setSendBusy(true);
    setSendError("");
    setSendStatus("");
    try {
      const created = await createAdminInvite({
        email: cleanEmail,
        role,
        department_id: role === "student" && departmentId ? departmentId : null,
        batch_id: role === "student" && batchId ? batchId : null,
      });
      setEmail("");
      setSendStatus(`Invite created for ${created.email} (single-use, expires ${created.expires_at}).`);
      await loadInvites(true);
    } catch (err) {
      setSendError(err instanceof ApiError ? err.message : "Could not create invite.");
    } finally {
      setSendBusy(false);
    }
  }

  async function handleRevoke(inviteId: string) {
    setRevokingId(inviteId);
    setSendError("");
    setSendStatus("");
    try {
      await revokeAdminInvite(inviteId);
      setSendStatus("Pending invite revoked cleanly.");
      await loadInvites(true);
    } catch (err) {
      setSendError(err instanceof ApiError ? err.message : "Could not revoke invite.");
    } finally {
      setRevokingId(null);
    }
  }

  const deptById = new Map(departments.map((d) => [d.id, `${d.name} (${d.code})`]));
  const batchById = new Map(batches.map((b) => [b.id, `${b.label} (${b.code})`]));

  return (
    <PortalShell
      title="University Invitations"
      allowedRoles={["university_admin"]}
      simulated={false}
    >
      <div className="space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <Link href="/university/dashboard" className="text-xs font-semibold text-blue-700 hover:underline">
            ← Back to University Dashboard
          </Link>
        </div>

        <section className="rounded-xl border border-blue-200 bg-blue-50 p-4 text-xs text-blue-950">
          <h2 className="text-sm font-bold text-slate-900">Privacy-Safe Invitation Controls</h2>
          <p className="mt-1">
            Send single-use, email-bound invitations (optionally assigning student department and batch). Accepted
            user accounts and active user directories are never listed or searchable here — only aggregate counts and
            pending invites awaiting acceptance appear below.
          </p>
        </section>

        {pageError && (
          <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            {pageError}
          </p>
        )}

        {loading ? (
          <p className="text-sm text-slate-600">Loading invitation status counts...</p>
        ) : (
          <>
            {/* Status Counts Only */}
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
              <h2 className="text-base font-bold text-slate-900">Invitation Status Counts</h2>
              <dl className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-xs text-slate-600">Pending</dt>
                  <dd data-testid="invite-count-pending" className="mt-1 text-lg font-bold text-slate-900">
                    {counts.pending}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-xs text-slate-600">Accepted</dt>
                  <dd data-testid="invite-count-accepted" className="mt-1 text-lg font-bold text-emerald-800">
                    {counts.accepted}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-xs text-slate-600">Revoked</dt>
                  <dd data-testid="invite-count-revoked" className="mt-1 text-lg font-bold text-amber-800">
                    {counts.revoked}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-xs text-slate-600">Expired</dt>
                  <dd data-testid="invite-count-expired" className="mt-1 text-lg font-bold text-slate-700">
                    {counts.expired}
                  </dd>
                </div>
              </dl>
            </section>

            {/* Send Invite Form */}
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
              <h2 className="text-base font-bold text-slate-900">Send Invitation</h2>
              <form onSubmit={(e) => void handleSendInvite(e)} className="mt-3 space-y-3 text-xs">
                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label htmlFor="invite-email" className="block font-medium text-slate-800">
                      Recipient email
                    </label>
                    <input
                      id="invite-email"
                      type="email"
                      required
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      placeholder="student@uni.edu"
                      className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                    />
                  </div>
                  <div>
                    <label htmlFor="invite-role" className="block font-medium text-slate-800">
                      Role
                    </label>
                    <select
                      id="invite-role"
                      value={role}
                      onChange={(e) => {
                        const nextRole = e.target.value as "student" | "university_staff" | "university_admin";
                        setRole(nextRole);
                        if (nextRole !== "student") {
                          setDepartmentId("");
                          setBatchId("");
                        }
                      }}
                      className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
                    >
                      <option value="student">Student</option>
                      <option value="university_staff">University Staff (read-only)</option>
                      <option value="university_admin">University Admin</option>
                    </select>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                  <div>
                    <label htmlFor="invite-dept" className="block font-medium text-slate-800">
                      Department (optional)
                    </label>
                    <select
                      id="invite-dept"
                      disabled={role !== "student"}
                      value={departmentId}
                      onChange={(e) => setDepartmentId(e.target.value)}
                      className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 disabled:bg-slate-100"
                    >
                      <option value="">None / assign later</option>
                      {departments.map((d) => (
                        <option key={d.id} value={d.id}>
                          {d.name} ({d.code})
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label htmlFor="invite-batch" className="block font-medium text-slate-800">
                      Batch (optional)
                    </label>
                    <select
                      id="invite-batch"
                      disabled={role !== "student"}
                      value={batchId}
                      onChange={(e) => setBatchId(e.target.value)}
                      className="mt-1 w-full rounded-md border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 disabled:bg-slate-100"
                    >
                      <option value="">None / assign later</option>
                      {batches.map((b) => (
                        <option key={b.id} value={b.id}>
                          {b.label} ({b.code})
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                {sendError && (
                  <p role="alert" className="rounded border border-red-200 bg-red-50 px-2.5 py-1.5 text-xs text-red-700">
                    {sendError}
                  </p>
                )}
                {sendStatus && (
                  <p role="status" className="rounded border border-emerald-200 bg-emerald-50 px-2.5 py-1.5 text-xs text-emerald-900">
                    {sendStatus}
                  </p>
                )}

                <button
                  type="submit"
                  disabled={sendBusy}
                  className="w-full rounded-lg bg-blue-700 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-800 disabled:opacity-50 sm:w-auto"
                >
                  {sendBusy ? "Sending..." : "Send invite"}
                </button>
              </form>
            </section>

            {/* Strictly Pending Invites Queue for Revocation */}
            <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:p-5">
              <h2 className="text-base font-bold text-slate-900">Pending Invites (Awaiting Acceptance)</h2>
              {pendingInvites.length === 0 ? (
                <p className="mt-2 text-xs text-slate-600">No pending invitations right now.</p>
              ) : (
                <ul className="mt-3 space-y-2">
                  {pendingInvites.map((inv) => (
                    <li
                      key={inv.id}
                      className="flex flex-col justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs sm:flex-row sm:items-center"
                    >
                      <div className="min-w-0 space-y-0.5">
                        <p className="font-semibold text-slate-900 break-all">{inv.email}</p>
                        <p className="text-slate-600">
                          Role: {inv.role}
                          {inv.department_id ? ` · Dept: ${deptById.get(inv.department_id) ?? inv.department_id}` : ""}
                          {inv.batch_id ? ` · Batch: ${batchById.get(inv.batch_id) ?? inv.batch_id}` : ""}
                        </p>
                      </div>
                      <button
                        type="button"
                        disabled={revokingId === inv.id}
                        onClick={() => void handleRevoke(inv.id)}
                        className="shrink-0 rounded-lg border border-red-300 bg-white px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-50 disabled:opacity-50"
                      >
                        {revokingId === inv.id ? "Revoking..." : "Revoke invite"}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </>
        )}
      </div>
    </PortalShell>
  );
}
