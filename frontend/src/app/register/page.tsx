"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { ApiError, registerStudent } from "@/lib/auth-client";

export default function RegisterPage() {
  const [tenantSlug, setTenantSlug] = useState("alpha-uni");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    setConfirmation("");
    setSubmitting(true);
    try {
      const res = await registerStudent({ tenantSlug, email, fullName, password });
      setConfirmation(res.message);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Registration request failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="mx-auto max-w-md px-4 py-12">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <h1 className="text-xl font-bold text-slate-900">Student Registration</h1>
        <p className="mt-1 text-xs text-slate-600">
          Requires an allowlisted university email domain and email OTP verification before login.
        </p>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label htmlFor="reg-tenant" className="block text-xs font-medium text-slate-700">
              Institution Slug
            </label>
            <input
              id="reg-tenant"
              type="text"
              required
              value={tenantSlug}
              onChange={(e) => setTenantSlug(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="reg-name" className="block text-xs font-medium text-slate-700">
              Full Name
            </label>
            <input
              id="reg-name"
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="reg-email" className="block text-xs font-medium text-slate-700">
              University Email
            </label>
            <input
              id="reg-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@alpha.edu.in"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>

          <div>
            <label htmlFor="reg-password" className="block text-xs font-medium text-slate-700">
              Password (min 12 characters)
            </label>
            <input
              id="reg-password"
              type="password"
              required
              minLength={12}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>

          {error && (
            <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
              {error}
            </p>
          )}

          {confirmation && (
            <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-800">
              <p className="font-medium">{confirmation}</p>
              <p className="mt-1 text-[11px]">
                Local dev note: check the FastAPI console for the SIMULATED OTP, then verify your code.
              </p>
              <Link
                href={`/verify-otp?tenant=${encodeURIComponent(tenantSlug)}&email=${encodeURIComponent(email)}`}
                className="mt-2 inline-block font-semibold text-blue-700 hover:underline"
              >
                Continue to Verify OTP →
              </Link>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-lg bg-blue-700 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-800 disabled:opacity-60"
          >
            {submitting ? "Submitting..." : "Create account"}
          </button>
        </form>

        <div className="mt-5 flex items-center justify-between border-t border-slate-100 pt-4 text-xs text-slate-600">
          <Link href="/login" className="text-blue-700 hover:underline">
            Already registered? Sign in
          </Link>
          <Link href="/verify-otp" className="text-blue-700 hover:underline">
            Verify OTP
          </Link>
        </div>
      </div>
    </main>
  );
}
