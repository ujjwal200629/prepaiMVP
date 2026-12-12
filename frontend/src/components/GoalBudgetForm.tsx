"use client";

import { useState, type FormEvent } from "react";
import { ApiError } from "@/lib/auth-client";
import type { StudentProfile } from "@/lib/learning-client";

interface GoalBudgetFormProps {
  initialProfile: StudentProfile;
  onSave: (input: { target_track: "data_analyst"; daily_minutes_budget: number }) => Promise<StudentProfile>;
}

const BUDGET_PRESETS = [15, 25, 45, 60] as const;

export function GoalBudgetForm({ initialProfile, onSave }: GoalBudgetFormProps) {
  const [targetTrack] = useState<"data_analyst">(initialProfile.target_track);
  const [budgetRaw, setBudgetRaw] = useState<string>(String(initialProfile.daily_minutes_budget));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [savedMessage, setSavedMessage] = useState("");

  async function handleSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setSavedMessage("");

    const parsed = Number(budgetRaw);
    if (!Number.isInteger(parsed) || parsed < 15 || parsed > 60) {
      setError("Please enter a daily budget between 15 and 60 minutes.");
      return;
    }

    setSaving(true);
    try {
      const updated = await onSave({
        target_track: targetTrack,
        daily_minutes_budget: parsed,
      });
      setBudgetRaw(String(updated.daily_minutes_budget));
      setSavedMessage(
        `Goal & ${updated.daily_minutes_budget}-minute daily budget saved. Your daily plan will adjust to match.`,
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save goal settings.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      <div>
        <label htmlFor="target-track" className="block text-xs font-semibold text-slate-800">
          Career Track
        </label>
        <select
          id="target-track"
          value={targetTrack}
          disabled
          aria-describedby="track-help"
          className="mt-1 w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-sm text-slate-900"
        >
          <option value="data_analyst">Data Analyst (Excel, SQL, Python basics, BI)</option>
        </select>
        <p id="track-help" className="mt-1 text-xs text-slate-600">
          MVP cohorts focus on the curated 48-skill Data Analyst career track.
        </p>
      </div>

      <div>
        <label htmlFor="daily-minutes-budget" className="block text-xs font-semibold text-slate-800">
          Daily study time budget (minutes)
        </label>
        <div className="mt-2 flex flex-wrap gap-2" role="group" aria-label="Preset daily time budgets">
          {BUDGET_PRESETS.map((mins) => {
            const selected = Number(budgetRaw) === mins;
            return (
              <button
                key={mins}
                type="button"
                aria-pressed={selected}
                onClick={() => {
                  setBudgetRaw(String(mins));
                  setError("");
                }}
                className={`rounded-md border px-3 py-1 text-xs font-semibold ${
                  selected
                    ? "border-blue-700 bg-blue-50 text-blue-800"
                    : "border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                {mins} min
              </button>
            );
          })}
        </div>
        <input
          id="daily-minutes-budget"
          type="number"
          min={15}
          max={60}
          step={1}
          value={budgetRaw}
          onChange={(e) => setBudgetRaw(e.target.value)}
          aria-describedby="budget-help"
          className="mt-2 w-full max-w-xs rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-blue-700 focus:outline-none"
        />
        <p id="budget-help" className="mt-1 text-xs text-slate-600">
          Allowed range: 15 to 60 minutes per day (maximum 4 prioritized items generated).
        </p>
      </div>

      {error && (
        <p role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs font-medium text-red-700">
          {error}
        </p>
      )}

      {savedMessage && (
        <p
          role="status"
          aria-live="polite"
          className="rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs font-medium text-emerald-800"
        >
          {savedMessage}
        </p>
      )}

      <button
        type="submit"
        disabled={saving}
        className="rounded-lg bg-blue-700 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-800 disabled:opacity-50"
      >
        {saving ? "Saving..." : "Save goal & daily budget"}
      </button>
    </form>
  );
}
