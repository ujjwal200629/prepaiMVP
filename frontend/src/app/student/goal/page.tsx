"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { GoalBudgetForm } from "@/components/GoalBudgetForm";
import { PortalShell } from "@/components/PortalShell";
import { StudentNav } from "@/components/StudentNav";
import { useAuth } from "@/context/AuthContext";
import { ApiError } from "@/lib/auth-client";
import {
  fetchStudentProfile,
  isConsentRequiredError,
  type StudentProfile,
  updateStudentProfile,
} from "@/lib/learning-client";

export default function StudentGoalPage() {
  const { status } = useAuth();
  const router = useRouter();
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (status !== "authenticated") return;
    let active = true;

    (async () => {
      try {
        const loaded = await fetchStudentProfile();
        if (!active) return;
        setProfile(loaded);
      } catch (err) {
        if (!active) return;
        if (isConsentRequiredError(err)) {
          router.replace("/student/consent");
          return;
        }
        setError(err instanceof ApiError ? err.message : "Could not load student goal profile.");
      }
    })();

    return () => {
      active = false;
    };
  }, [status, router]);

  async function handleSave(input: { target_track: "data_analyst"; daily_minutes_budget: number }) {
    const updated = await updateStudentProfile(input);
    setProfile(updated);
    return updated;
  }

  return (
    <PortalShell title="Goal & Daily Budget" allowedRoles={["student"]} simulated={false}>
      <StudentNav />

      {error && (
        <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-700">
          {error}
        </p>
      )}

      {!profile ? (
        <p className="text-sm text-slate-600">Loading your career goal settings...</p>
      ) : (
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
            <div>
              <h2 className="text-base font-semibold text-slate-900">Configure Career Track &amp; Study Budget</h2>
              <p className="mt-1 text-xs text-slate-600">
                Choose a sustainable daily study window (15–60 minutes). Your deterministic plan stays strictly within
                this budget and never queues more than 4 focused items per day.
              </p>
            </div>
            <Link
              href="/student/dashboard"
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Back to Today&apos;s Plan →
            </Link>
          </div>

          <div className="mt-5">
            <GoalBudgetForm initialProfile={profile} onSave={handleSave} />
          </div>
        </section>
      )}
    </PortalShell>
  );
}
