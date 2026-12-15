"use client";

import type { ButtonHTMLAttributes, ReactNode } from "react";

export type BadgeTone = "neutral" | "accent" | "success" | "warning" | "danger" | "info";

const BADGE_STYLES: Record<BadgeTone, string> = {
  neutral: "bg-[var(--pv-surface-2)] text-[var(--pv-text-muted)] border-[var(--pv-border)]",
  accent: "bg-[var(--pv-accent-soft)] text-[var(--pv-accent-text)] border-[var(--pv-accent)]/30",
  success: "bg-[var(--pv-success-soft)] text-[var(--pv-success)] border-[var(--pv-success-border)]",
  warning: "bg-[var(--pv-warning-soft)] text-[var(--pv-warning)] border-[var(--pv-warning-border)]",
  danger: "bg-[var(--pv-danger-soft)] text-[var(--pv-danger)] border-[var(--pv-danger-border)]",
  info: "bg-[var(--pv-info-soft)] text-[var(--pv-info)] border-[var(--pv-info-border)]",
};

export function PreviewBadge({
  tone = "neutral",
  children,
  className = "",
}: {
  tone?: BadgeTone;
  children: ReactNode;
  className?: string;
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-tight ${BADGE_STYLES[tone]} ${className}`}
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
    "inline-flex items-center justify-center gap-1.5 rounded-[var(--pv-radius-md)] font-semibold transition active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50";
  const sizes = size === "sm" ? "px-2.5 py-1.5 text-xs" : "px-3.5 py-2 text-xs sm:text-sm";
  const variants = {
    primary: "bg-[var(--pv-accent)] text-white hover:bg-[var(--pv-accent-hover)] shadow-xs",
    secondary:
      "border border-[var(--pv-border)] bg-[var(--pv-surface)] text-[var(--pv-text)] hover:bg-[var(--pv-surface-2)]",
    ghost: "text-[var(--pv-text-muted)] hover:bg-[var(--pv-surface-2)] hover:text-[var(--pv-text)]",
    danger:
      "border border-[var(--pv-danger-border)] bg-[var(--pv-danger-soft)] text-[var(--pv-danger)] hover:opacity-90",
  }[variant];

  return (
    <button className={`${base} ${sizes} ${variants} ${className}`} {...props}>
      {children}
    </button>
  );
}

export function PreviewCard({
  children,
  className = "",
  title,
  subtitle,
  action,
}: {
  children: ReactNode;
  className?: string;
  title?: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <section className={`preview-card p-4 sm:p-5 ${className}`}>
      {(title || subtitle || action) && (
        <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
          <div>
            {title && <h2 className="text-sm font-semibold text-[var(--pv-text)] sm:text-base">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-xs text-[var(--pv-text-muted)]">{subtitle}</p>}
          </div>
          {action && <div className="shrink-0">{action}</div>}
        </div>
      )}
      {children}
    </section>
  );
}

export function PageHeader({
  eyebrow,
  title,
  purpose,
  actions,
}: {
  eyebrow?: string;
  title: string;
  purpose: string;
  actions?: ReactNode;
}) {
  return (
    <header className="mb-6 flex flex-wrap items-start justify-between gap-4 border-b border-[var(--pv-border)] pb-4">
      <div className="max-w-3xl">
        {eyebrow && (
          <p className="text-[11px] font-semibold uppercase tracking-wider text-[var(--pv-accent)]">{eyebrow}</p>
        )}
        <h1 className="mt-0.5 text-xl font-bold tracking-tight text-[var(--pv-text)] sm:text-2xl">{title}</h1>
        <p className="mt-1 text-xs leading-relaxed text-[var(--pv-text-muted)] sm:text-sm">{purpose}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </header>
  );
}

export function ProgressRing({
  completed,
  total,
  label,
  size = 92,
}: {
  completed: number;
  total: number;
  label: string;
  size?: number;
}) {
  const stroke = 8;
  const radius = (size - stroke) / 2;
  const circ = 2 * Math.PI * radius;
  const ratio = total > 0 ? Math.min(1, Math.max(0, completed / total)) : 0;
  const dashOffset = circ * (1 - ratio);

  return (
    <div className="flex items-center gap-3">
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} className="-rotate-90" role="img" aria-label={label}>
        <circle cx={size / 2} cy={size / 2} r={radius} fill="none" stroke="var(--pv-surface-2)" strokeWidth={stroke} />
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
          className="transition-all duration-300"
        />
      </svg>
      <div>
        <div className="text-lg font-bold text-[var(--pv-text)]">
          {completed} / {total}
        </div>
        <div className="text-xs text-[var(--pv-text-muted)]">{label}</div>
      </div>
    </div>
  );
}

export function ProgressBar({
  value,
  max = 100,
  label,
  tone = "accent",
}: {
  value: number;
  max?: number;
  label?: string;
  tone?: "accent" | "success" | "warning";
}) {
  const pct = max > 0 ? Math.min(100, Math.max(0, Math.round((value / max) * 100))) : 0;
  const fill =
    tone === "success"
      ? "bg-[var(--pv-success)]"
      : tone === "warning"
        ? "bg-[var(--pv-warning)]"
        : "bg-[var(--pv-accent)]";

  return (
    <div>
      {label && (
        <div className="mb-1 flex items-center justify-between text-xs text-[var(--pv-text-muted)]">
          <span>{label}</span>
          <span className="font-medium text-[var(--pv-text)]">
            {value} / {max}
          </span>
        </div>
      )}
      <div className="h-2 w-full overflow-hidden rounded-full bg-[var(--pv-surface-2)]">
        <div className={`h-full rounded-full transition-all duration-300 ${fill}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

export function TabList<T extends string>({
  tabs,
  active,
  onChange,
  ariaLabel,
}: {
  tabs: readonly { id: T; label: string; count?: string }[];
  active: T;
  onChange: (id: T) => void;
  ariaLabel: string;
}) {
  return (
    <div role="tablist" aria-label={ariaLabel} className="flex flex-wrap gap-1.5 border-b border-[var(--pv-border)] pb-2">
      {tabs.map((tab) => {
        const selected = tab.id === active;
        return (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={selected}
            onClick={() => onChange(tab.id)}
            className={`inline-flex items-center gap-1.5 rounded-[var(--pv-radius-md)] px-3 py-1.5 text-xs font-semibold transition ${
              selected
                ? "bg-[var(--pv-accent)] text-white shadow-xs"
                : "bg-[var(--pv-surface-2)] text-[var(--pv-text-muted)] hover:text-[var(--pv-text)]"
            }`}
          >
            <span>{tab.label}</span>
            {tab.count && <span className="opacity-80">({tab.count})</span>}
          </button>
        );
      })}
    </div>
  );
}

export function PreviewDialog({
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
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4"
      role="dialog"
      aria-modal="true"
      aria-label={title}
    >
      <div className="preview-card w-full max-w-lg p-5 shadow-xl">
        <div className="flex items-start justify-between gap-3 border-b border-[var(--pv-border)] pb-3">
          <h2 className="text-base font-bold text-[var(--pv-text)]">{title}</h2>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close dialog"
            className="rounded-md px-2 py-1 text-xs font-semibold text-[var(--pv-text-muted)] hover:bg-[var(--pv-surface-2)]"
          >
            Close
          </button>
        </div>
        <div className="mt-4">{children}</div>
      </div>
    </div>
  );
}

export function SkeletonBlock({ className = "h-4 w-full" }: { className?: string }) {
  return <div className={`animate-pulse rounded-[var(--pv-radius-sm)] bg-[var(--pv-surface-2)] ${className}`} aria-hidden="true" />;
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="rounded-[var(--pv-radius-lg)] border border-dashed border-[var(--pv-border-strong)] bg-[var(--pv-surface-2)]/60 p-6 text-center">
      <p className="text-sm font-semibold text-[var(--pv-text)]">{title}</p>
      <p className="mx-auto mt-1 max-w-md text-xs text-[var(--pv-text-muted)]">{description}</p>
      {action && <div className="mt-3">{action}</div>}
    </div>
  );
}
