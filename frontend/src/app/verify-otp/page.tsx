"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useState, type FormEvent } from "react";
import { ApiError, verifyOtpCode } from "@/lib/auth-client";

function VerifyOtpForm() {
  const params = useSearchParams();
  const [tenantSlug, setTenantSlug] = useState(params.get("tenant") ?? "alpha-uni");
  const [email, setEmail] = useState(params.get("email") ?? "");
  const [otpCode, setOtpCode] = useState("");
  const [verified, setVerified] = useState(false);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setVerified(false);
    setSubmitting(true);
    try {
      await verifyOtpCode({ tenantSlug, email, otpCode });
      setVerified(true);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Invalid or expired verification code.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
      <h1 className="text-xl font-bold text-slate-900">Verify Email Code</h1>
      <p className="mt-1 text-xs text-slate-600">
        Enter the 6-digit verification code printed in the local SIMULATED API console.
      </p>

      <form onSubmit={handleSubmit} className="mt-5 space-y-4">
        <div>
          <label htmlFor="otp-tenant" className="block text-xs font-medium text-slate-700">
            Institution Slug
          </label>
          <input
            id="otp-tenant"
            type="text"
            required
            value={tenantSlug}
            onChange={(e) => setTenantSlug(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="otp-email" className="block text-xs font-medium text-slate-700">
            Email
          </label>
          <input
            id="otp-email"
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="otp-code" className="block text-xs font-medium text-slate-700">
            Verification Code
          </label>
          <input
            id="otp-code"
            type="text"
            required
            maxLength={12}
            value={otpCode}
            onChange={(e) => setOtpCode(e.target.value)}
            placeholder="123456"
            className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm tracking-widest focus:border-blue-600 focus:outline-none"
          />
        </div>

        {error && (
          <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
            {error}
          </p>
        )}

        {verified && (
          <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800">
            <p className="font-semibold">Email verified cleanly.</p>
            <Link href="/login" className="mt-1 inline-block font-semibold text-blue-700 hover:underline">
              Proceed to Sign in →
            </Link>
          </div>
        )}

        <button
          type="submit"
          disabled={submitting}
          className="w-full rounded-lg bg-blue-700 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800 disabled:opacity-60"
        >
          {submitting ? "Verifying..." : "Verify code"}
        </button>
      </form>
    </div>
  );
}

export default function VerifyOtpPage() {
  return (
    <main className="mx-auto max-w-md px-4 py-12">
      <Suspense fallback={<p className="text-sm text-slate-600">Loading form...</p>}>
        <VerifyOtpForm />
      </Suspense>
    </main>
  );
}
