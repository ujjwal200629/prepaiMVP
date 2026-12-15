"use client";

import Link from "next/link";
import { IconShield } from "@/preview/components/Icons";
import { PageHeader, PreviewBadge, PreviewButton, PreviewCard } from "@/preview/components/ui";
import {
  ADMIN_AGENT_CONFIG_ROWS,
  ADMIN_AUDIT_LOG_EXAMPLES,
  ADMIN_ILLUSTRATIVE_AI_COSTS,
  ADMIN_TENANT_EXAMPLES,
  ADMIN_VERIFICATION_QUEUE,
} from "@/preview/data/portals";
import { usePreviewState } from "@/preview/state/PreviewStateContext";

export default function PreviewAdminPage() {
  const { verificationDecisions, setVerificationDecision } = usePreviewState();

  return (
    <div>
      <PageHeader
        eyebrow="Concept Screen 11 · Super Admin Operations View"
        title="Platform Operations, Verification Queue & Cost Guardrails (Concept)"
        purpose="Multi-tenant oversight, human-in-the-loop content & opportunity approval queues, agent autonomy controls, illustrative AI budgets, and audit logs."
        actions={
          <Link
            href="/admin/tenants"
            className="inline-flex items-center gap-1.5 rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface)] px-3 py-1.5 text-xs font-semibold text-[var(--pv-text)] hover:bg-[var(--pv-surface-2)]"
          >
            <IconShield className="h-3.5 w-3.5 text-[var(--pv-accent)]" />
            <span>Open Working Super Admin Shell →</span>
          </Link>
        }
      />

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Tenants Directory */}
        <PreviewCard title="Tenant Directory (Concept)" subtitle="Isolated via tenant_id + FORCE ROW LEVEL SECURITY">
          <ul className="space-y-2.5 text-xs">
            {ADMIN_TENANT_EXAMPLES.map((t) => (
              <li
                key={t.slug}
                className="flex flex-wrap items-center justify-between gap-2 rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3"
              >
                <div>
                  <p className="font-bold text-[var(--pv-text)]">{t.name}</p>
                  <p className="preview-mono text-[11px] text-[var(--pv-text-subtle)]">{t.slug}</p>
                </div>
                <div className="flex gap-1.5">
                  <PreviewBadge tone="info">{t.rls}</PreviewBadge>
                  <PreviewBadge tone="neutral">{t.status}</PreviewBadge>
                </div>
              </li>
            ))}
          </ul>
        </PreviewCard>

        {/* Human Verification Queue */}
        <PreviewCard
          title="Content & Opportunity Verification Queue"
          subtitle="Nothing becomes visible in production without human review & hash lock"
          action={<PreviewBadge tone="warning">Human Gate</PreviewBadge>}
        >
          <div className="space-y-3 text-xs">
            {ADMIN_VERIFICATION_QUEUE.map((q) => {
              const status = verificationDecisions[q.id] ?? "Pending";
              return (
                <div
                  key={q.id}
                  className="rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-3"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <PreviewBadge tone="accent">{q.kind}</PreviewBadge>
                    <PreviewBadge
                      tone={
                        status === "Approved (Example)"
                          ? "success"
                          : status === "Returned for Edit"
                            ? "warning"
                            : "neutral"
                      }
                    >
                      {status}
                    </PreviewBadge>
                  </div>
                  <p className="mt-1.5 font-bold text-[var(--pv-text)]">{q.title}</p>
                  <p className="mt-0.5 text-[11px] text-[var(--pv-text-muted)]">Source: {q.submittedBy}</p>
                  <div className="mt-2.5 flex flex-wrap gap-2">
                    <PreviewButton
                      size="sm"
                      variant="secondary"
                      onClick={() => setVerificationDecision(q.id, "Approved (Example)")}
                    >
                      Mark Approved (Example)
                    </PreviewButton>
                    <PreviewButton
                      size="sm"
                      variant="ghost"
                      onClick={() => setVerificationDecision(q.id, "Returned for Edit")}
                    >
                      Return for Edit
                    </PreviewButton>
                  </div>
                </div>
              );
            })}
          </div>
        </PreviewCard>

        {/* Agent Configuration */}
        <PreviewCard title="Agent Autonomy Configuration" subtitle="Strict separation between automated workflows and approval gates">
          <div className="space-y-2 text-xs">
            {ADMIN_AGENT_CONFIG_ROWS.map((row) => (
              <div
                key={row.agent}
                className="flex flex-wrap items-start justify-between gap-2 rounded-[var(--pv-radius-sm)] border border-[var(--pv-border)] p-2.5"
              >
                <div>
                  <p className="font-bold text-[var(--pv-text)]">{row.agent}</p>
                  <p className="text-[11px] text-[var(--pv-text-muted)]">{row.detail}</p>
                </div>
                <PreviewBadge tone={row.mode.includes("REQUIRED") ? "warning" : "info"}>{row.mode}</PreviewBadge>
              </div>
            ))}
          </div>
        </PreviewCard>

        {/* Illustrative AI Cost Monitor & Audit Log */}
        <div className="space-y-5">
          <PreviewCard
            title="AI Cost Monitor (Illustrative)"
            subtitle="Deterministic code handles grading, scheduling, and matching to keep inference bounded"
            action={<PreviewBadge tone="warning">Illustrative Planning Numbers</PreviewBadge>}
          >
            <ul className="space-y-2 text-xs">
              {ADMIN_ILLUSTRATIVE_AI_COSTS.map((c) => (
                <li
                  key={c.item}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-[var(--pv-radius-sm)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)]/40 p-2.5"
                >
                  <span className="font-medium text-[var(--pv-text)]">{c.item}</span>
                  <PreviewBadge tone="neutral">{c.estimateExample}</PreviewBadge>
                </li>
              ))}
            </ul>
          </PreviewCard>

          <PreviewCard title="Platform Audit Log (Example)" subtitle="Immutable append-only history">
            <div className="space-y-2 text-xs">
              {ADMIN_AUDIT_LOG_EXAMPLES.map((log) => (
                <div
                  key={`${log.time}-${log.action}`}
                  className="rounded-[var(--pv-radius-sm)] border border-[var(--pv-border)] p-2.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="preview-mono font-bold text-[var(--pv-text)]">{log.action}</span>
                    <span className="text-[11px] text-[var(--pv-text-subtle)]">{log.time}</span>
                  </div>
                  <p className="mt-0.5 text-[var(--pv-text-muted)]">
                    Actor: {log.actor} · {log.scope}
                  </p>
                </div>
              ))}
            </div>
          </PreviewCard>
        </div>
      </div>
    </div>
  );
}
