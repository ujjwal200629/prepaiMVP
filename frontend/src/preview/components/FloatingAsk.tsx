"use client";

import { useState } from "react";
import { IconChat, IconX } from "@/preview/components/Icons";
import { PreviewButton } from "@/preview/components/ui";
import { FLOATING_ASK_CHIPS } from "@/preview/data/projectsPassportAsk";

export function FloatingAsk() {
  const [open, setOpen] = useState(false);
  const [selectedId, setSelectedId] = useState<string>(FLOATING_ASK_CHIPS[0].id);

  const activeItem =
    FLOATING_ASK_CHIPS.find((c) => c.id === selectedId) ?? FLOATING_ASK_CHIPS[0];

  return (
    <div className="fixed right-4 bottom-20 z-40 md:right-6 md:bottom-6">
      {open && (
        <section
          aria-label="Quick help panel"
          className="pv-glass-strong mb-3 w-[min(92vw,360px)] rounded-[22px] p-4 shadow-xl"
        >
          <div className="flex items-center justify-between gap-2 border-b border-[var(--pv-glass-outer-ring)] pb-2.5">
            <div>
              <h2 className="text-sm font-bold text-[var(--pv-text)]">Ask PrepAI</h2>
              <p className="text-[11px] text-[var(--pv-text-muted)]">Guided by your track and checklist</p>
            </div>
            <button
              type="button"
              onClick={() => setOpen(false)}
              aria-label="Close Ask panel"
              className="rounded-full p-1 text-[var(--pv-text-muted)] hover:bg-[var(--pv-surface-subtle)]"
            >
              <IconX className="h-4 w-4" />
            </button>
          </div>

          <div className="mt-3 flex flex-wrap gap-1.5">
            {FLOATING_ASK_CHIPS.map((chip) => (
              <PreviewButton
                key={chip.id}
                size="sm"
                variant={chip.id === selectedId ? "primary" : "secondary"}
                aria-pressed={chip.id === selectedId}
                onClick={() => setSelectedId(chip.id)}
              >
                {chip.question}
              </PreviewButton>
            ))}
          </div>

          <div className="mt-3 rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-3.5 text-xs">
            <p className="font-semibold text-[var(--pv-accent)]">{activeItem.question}</p>
            <p className="mt-1.5 leading-relaxed text-[var(--pv-text)]">{activeItem.answer}</p>
          </div>
        </section>
      )}

      <div className="flex justify-end">
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          aria-label="Open Ask panel"
          className="inline-flex items-center gap-2 rounded-[var(--pv-radius-pill)] bg-[var(--pv-accent)] px-4 py-2.5 text-xs font-semibold text-white shadow-lg transition hover:bg-[var(--pv-accent-hover)]"
        >
          <IconChat className="h-4 w-4" />
          <span>Ask</span>
        </button>
      </div>
    </div>
  );
}
