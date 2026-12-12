"use client";

export function DraftContentBanner({ visible }: { visible: boolean }) {
  if (!visible) return null;
  return (
    <div
      role="status"
      data-testid="draft-content-banner"
      className="rounded-xl border border-amber-300 bg-amber-50 px-4 py-3 text-xs text-amber-950"
    >
      <span className="mr-2 inline-block rounded bg-amber-200 px-2 py-0.5 font-bold uppercase tracking-wide text-amber-950">
        DRAFT CONTENT
      </span>
      This content is still being reviewed. Do not rely on it yet.
    </div>
  );
}
