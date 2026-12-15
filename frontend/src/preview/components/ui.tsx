"use client";

import type { ButtonHTMLAttributes, ReactNode } from "react";

export type ChipTone = "neutral" | "accent" | "success" | "warning" | "danger";

const CHIP_STYLES: Record<ChipTone, string> = {
  neutral: "border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] text-[var(--pv-text-muted)]",
  accent: "border-[var(--pv-accent-border)] bg-[var(--pv-accent-soft)] text-[var(--pv-accent)]",
  success: "border-[var(--pv-success-border)] bg-[var(--pv-success-soft)] text-[var(--pv-success)]",
  warning: "border-[var(--pv-warning-border)] bg-[var(--pv-warning-soft)] text-[var(--pv-warning)]",
  danger: "border-[var(--pv-danger-border)] bg-[var(--pv-danger-soft)] text-[var(--pv-danger)]",
};

export function Chip({
  tone = "neutral",
  children,
  className = "",
}: {
  tone?: ChipTone;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-[var(--pv-radius-pill)] border px-2.5 py-0.5 text-[11px] font-semibold tracking-tight ${CHIP_STYLES[tone]} ${className}`}
    >
      {children}
    </span>
  );
}

export function PreviewButton({
  variant = "primary",
  size = "md",
  className = "",
  children,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md";
}) {
  const base =
    "inline-flex items-center justify-center gap-1.5 rounded-[var(--pv-radius-inner)] font-semibold transition duration-200 active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-50";
  const sizes = size === "sm" ? "px-3 py-1.5 text-xs" : "px-4 py-2 text-xs sm:text-sm";
  const variants = {
    primary: "bg-[var(--pv-accent)] text-white hover:bg-[var(--pv-accent-hover)] shadow-sm",
    secondary:
      "border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] text-[var(--pv-text)] hover:bg-[var(--pv-glass-bg-strong)]",
    ghost: "text-[var(--pv-text-muted)] hover:bg-[var(--pv-surface-subtle)] hover:text-[var(--pv-text)]",
    danger:
      "border border-[var(--pv-danger-border)] bg-[var(--pv-danger-soft)] text-[var(--pv-danger)] hover:opacity-90",
  }[variant];

  return (
    <button className={`${base} ${sizes} ${variants} ${className}`} {...props}>
      {children}
    </button>
  );
}

export function GlassCard({
  children,
  title,
  subtitle,
  action,
  interactive = false,
  className = "",
}: {
  children: ReactNode;
  title?: string;
  subtitle?: string;
  action?: ReactNode;
  interactive?: boolean;
  className?: string;
}) {
  return (
    <section
      className={`pv-glass p-5 sm:p-6 ${interactive ? "pv-hover-lift" : ""} ${className}`}
    >
      {(title || subtitle || action) && (
        <div className="mb-4 flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0">
            {title && (
              <h2 className="text-base font-semibold tracking-tight text-[var(--pv-text)]">
                {title}
              </h2>
            )}
            {subtitle && (
              <p className="mt-0.5 text-xs leading-relaxed text-[var(--pv-text-muted)]">{subtitle}</p>
            )}
          </div>
          {action && <div className="shrink-0">{action}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

export function SectionHeader({
  title,
  purpose,
  actions,
}: {
  title: string;
  purpose: string;
  actions?: ReactNode;
}) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-2xl">
        <h1 className="text-2xl font-bold tracking-tight text-[var(--pv-text)] sm:text-3xl">{title}</h1>
        <p className="mt-1 text-sm leading-relaxed text-[var(--pv-text-muted)]">{purpose}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </header>
  );
}

export function ProgressRing({
  completed,
  total,
  label,
  size = 88,
}: {
  completed: number;
  total: number;
  label: string;
  size?: number;
}) {
  const stroke = 7;
  const radius = (size - stroke) / 2;
  const circ = 2 * Math.PI * radius;
  const ratio = total > 0 ? Math.min(1, Math.max(0, completed / total)) : 0;
  const dashOffset = circ * (1 - ratio);

  return (
    <div className="flex items-center gap-4">
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="-rotate-90 shrink-0" role="img" aria-label={label}>
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="var(--pv-surface-subtle)" strokeWidth={stroke} />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={radius}
          fill="none"
          stroke="var(--pv-accent)"
          strokeWidth={stroke}
          strokeDasharray={circ}
          strokeDashoffset={dashOffset}
          strokeLinecap="round"
          className="transition-all duration-300 ease-out"
        />
      </svg>
      <div>
        <div className="pv-tabular text-xl font-bold tracking-tight text-[var(--pv-text)]">
          {completed} of {total}
        </div>
        <div className="text-xs text-[var(--pv-text-muted)]">{label}</div>
      </div>
    </div>
  );
}

export function Stepper({
  steps,
}: {
  steps: readonly { title: string; detail: string; state: "done" | "current" | "upcoming" }[];
}) {
  return (
    <ol className="grid gap-3 md:grid-cols-4">
      {steps.map((step, idx) => {
        const tone =
          step.state === "done"
            ? "border-[var(--pv-success-border)] bg-[var(--pv-success-soft)]"
            : step.state === "current"
              ? "border-[var(--pv-accent-border)] bg-[var(--pv-accent-soft)]"
              : "border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)]";
        const badgeColor =
          step.state === "done"
            ? "text-[var(--pv-success)]"
            : step.state === "current"
              ? "text-[var(--pv-accent)]"
              : "text-[var(--pv-text-subtle)]";

        return (
          <li key={step.title} className={`rounded-[var(--pv-radius-inner)] border p-3.5 transition ${tone}`}>
            <div className="flex items-center justify-between gap-2">
              <span className={`pv-tabular text-[11px] font-bold uppercase tracking-wider ${badgeColor}`}>
                Step {idx + 1}
              </span>
              {step.state !== "upcoming" && (
                <Chip tone={step.state === "done" ? "success" : "accent"}>
                  {step.state === "done" ? "Completed" : "Current"}
                </Chip>
              )}
            </div>
            <p className="mt-1.5 text-sm font-semibold text-[var(--pv-text)]">{step.title}</p>
            <p className="mt-1 text-xs leading-relaxed text-[var(--pv-text-muted)]">{step.detail}</p>
          </li>
        );
      })}
    </ol>
  );
}

export function Tabs<T extends string>({
  items,
  active,
  onChange,
  ariaLabel,
}: {
  items: readonly { id: T; label: string }[];
  active: T;
  onChange: (id: T) => void;
  ariaLabel: string;
}) {
  return (
    <div
      role="tablist"
      aria-label={ariaLabel}
      className="inline-flex max-w-full flex-wrap gap-1.5 rounded-[var(--pv-radius-inner)] border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-1"
    >
      {items.map((item) => {
        const selected = item.id === active;
        return (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={selected}
            onClick={() => onChange(item.id)}
            className={`rounded-[10px] px-3 py-1.5 text-xs font-semibold transition duration-200 ${
              selected
                ? "bg-[var(--pv-accent)] text-white shadow-xs"
                : "text-[var(--pv-text-muted)] hover:text-[var(--pv-text)]"
            }`}
          >
            {item.label}
          </button>
        );
      })}
    </div>
  );
}

export function Sheet({
  open,
  title,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: ReactNode;
}) {
  if (!open) return null;
  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-slate-950/50 p-0 sm:items-center sm:p-4"
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div className="pv-glass-strong w-full max-w-lg rounded-t-[24px] p-6 sm:rounded-[24px]">
        <div className="flex items-start justify-between gap-3 border-b border-[var(--pv-glass-outer-ring)] pb-3">
          <h2 className="text-base font-bold text-[var(--pv-text)]">{title}</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close panel"
            className="rounded-[10px] px-2.5 py-1 text-xs font-semibold text-[var(--pv-text-muted)] hover:bg-[var(--pv-surface-subtle)]"
          >
            Close
          </button>
        </div>
        <div className="mt-4">{children}</div>
      </div>
    </div>
  );
}

export function Toast({
  message,
  onDismiss,
}: {
  message: string | null;
  onDismiss: () => void;
}) {
  return (
    <div
      aria-live="polite"
      className="pointer-events-none fixed bottom-20 left-1/2 z-50 w-max max-w-[92vw] -translate-x-1/2 md:bottom-6"
    >
      {message && (
        <div className="pv-glass-strong pointer-events-auto flex items-center gap-3 rounded-[var(--pv-radius-pill)] px-4 py-2 text-xs font-medium text-[var(--pv-text)] shadow-lg">
          <span>{message}</span>
          <button
            type="button"
            onClick={onDismiss}
            aria-label="Dismiss message"
            className="font-semibold text-[var(--pv-accent)] hover:underline"
          >
            OK
          </button>
        </div>
      )}
    </div>
  );
}

export function EmptyState({
  title,
  description,
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="rounded-[var(--pv-radius-inner)] border border-dashed border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] p-6 text-center">
      <p className="text-sm font-semibold text-[var(--pv-text)]">{title}</p>
      <p className="mt-1 text-xs text-[var(--pv-text-muted)]">{description}</p>
    </div>
  );
}

export function SkeletonBar({ className = "h-4 w-full" }: { className?: string }) {
  return <div className={`animate-pulse rounded-[8px] bg-[var(--pv-surface-subtle)] ${className}`} aria-hidden="true" />;
}
