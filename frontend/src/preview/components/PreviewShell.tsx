"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import {
  IconBook,
  IconCompass,
  IconFolder,
  IconHome,
  IconMoon,
  IconPassport,
  IconSun,
  IconTerminal,
  IconVideo,
} from "@/preview/components/Icons";
import { FloatingAsk } from "@/preview/components/FloatingAsk";
import { Chip, Toast } from "@/preview/components/ui";
import { STUDENT_NAV_ITEMS, STUDENT_PROFILE } from "@/preview/data/navigation";
import { usePreviewState } from "@/preview/state/PreviewStateContext";

function navIcon(href: string) {
  const cls = "h-4 w-4 shrink-0";
  switch (href) {
    case "/preview":
      return <IconHome className={cls} />;
    case "/preview/learn":
      return <IconBook className={cls} />;
    case "/preview/practice":
      return <IconTerminal className={cls} />;
    case "/preview/opportunities":
      return <IconCompass className={cls} />;
    case "/preview/projects":
      return <IconFolder className={cls} />;
    case "/preview/interview":
      return <IconVideo className={cls} />;
    case "/preview/passport":
      return <IconPassport className={cls} />;
    default:
      return <IconHome className={cls} />;
  }
}

export function PreviewShell({ children }: { children: ReactNode }) {
  const pathname = usePathname() || "/preview";
  const { theme, toggleTheme, toastMessage, dismissToast } = usePreviewState();

  return (
    <div data-theme={theme} className="pv-root pv-mesh-canvas min-h-screen pb-24 md:pb-0">
      <div className="pv-mesh-layer" aria-hidden="true" />

      <div className="relative z-10 mx-auto flex min-h-screen max-w-[1440px]">
        {/* Slim Frosted Glass Sidebar (Desktop >= md) */}
        <aside
          aria-label="Student workspace navigation"
          className="hidden w-56 shrink-0 p-4 md:sticky md:top-0 md:flex md:h-screen md:flex-col md:justify-between"
        >
          <div className="pv-glass flex h-full flex-col justify-between p-4">
            <div>
              {/* Brand + Light/Dark Theme Toggle */}
              <div className="flex items-center justify-between gap-2 pb-4">
                <Link href="/preview" className="text-lg font-bold tracking-tight text-[var(--pv-text)]">
                  PrepAI
                </Link>
                <button
                  type="button"
                  onClick={toggleTheme}
                  aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
                  className="inline-flex h-8 w-8 items-center justify-center rounded-full border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] text-[var(--pv-text)] transition hover:bg-[var(--pv-glass-bg-strong)]"
                >
                  {theme === "dark" ? <IconSun className="h-4 w-4" /> : <IconMoon className="h-4 w-4" />}
                </button>
              </div>

              {/* Navigation Links (7 Student Sections) */}
              <nav aria-label="Primary" className="space-y-1">
                {STUDENT_NAV_ITEMS.map((item) => {
                  const active = pathname === item.href;
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      aria-current={active ? "page" : undefined}
                      className={`flex items-center gap-2.5 rounded-[var(--pv-radius-inner)] px-3 py-2 text-[13px] font-medium transition duration-200 ${
                        active
                          ? "bg-[var(--pv-accent)] text-white shadow-xs"
                          : "text-[var(--pv-text-muted)] hover:bg-[var(--pv-surface-subtle)] hover:text-[var(--pv-text)]"
                      }`}
                    >
                      {navIcon(item.href)}
                      <span>{item.label}</span>
                    </Link>
                  );
                })}
              </nav>
            </div>

            {/* Profile Card + Discreet Chip */}
            <div className="border-t border-[var(--pv-glass-outer-ring)] pt-3">
              <p className="text-xs font-semibold text-[var(--pv-text)]">{STUDENT_PROFILE.name}</p>
              <p className="text-[11px] text-[var(--pv-text-muted)]">{STUDENT_PROFILE.track} · {STUDENT_PROFILE.degree}</p>
              <p className="mt-0.5 text-[11px] text-[var(--pv-text-subtle)]">{STUDENT_PROFILE.universityPlain}</p>
              <div className="mt-2">
                <Chip>Prototype · sample data</Chip>
              </div>
            </div>
          </div>
        </aside>

        {/* Main Content Column */}
        <div className="flex min-w-0 flex-1 flex-col">
          {/* Compact Mobile Header (hidden on desktop) */}
          <div className="sticky top-0 z-30 flex items-center justify-between gap-3 px-4 py-3 md:hidden">
            <div className="pv-glass-strong flex w-full items-center justify-between rounded-[var(--pv-radius-pill)] px-4 py-2">
              <div className="min-w-0">
                <Link href="/preview" className="text-sm font-bold tracking-tight text-[var(--pv-text)]">
                  PrepAI
                </Link>
                <span className="ml-2 text-[11px] text-[var(--pv-text-muted)]">{STUDENT_PROFILE.name}</span>
              </div>
              <button
                type="button"
                onClick={toggleTheme}
                aria-label={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
                className="inline-flex h-7 w-7 items-center justify-center rounded-full border border-[var(--pv-glass-outer-ring)] bg-[var(--pv-surface-subtle)] text-[var(--pv-text)]"
              >
                {theme === "dark" ? <IconSun className="h-3.5 w-3.5" /> : <IconMoon className="h-3.5 w-3.5" />}
              </button>
            </div>
          </div>

          <main className="pv-stagger-in mx-auto w-full max-w-[1200px] flex-1 px-4 pt-2 pb-10 sm:px-8 sm:pt-8">
            {children}

            {/* Discreet Honesty Footer */}
            <footer className="mt-12 flex flex-wrap items-center justify-between gap-2 border-t border-[var(--pv-glass-outer-ring)] pt-5 text-[11px] text-[var(--pv-text-subtle)]">
              <p>Sample university and student. Recommendations and interview questions are scripted in this prototype.</p>
              <Chip>Prototype · sample data</Chip>
            </footer>
          </main>
        </div>
      </div>

      {/* Bottom Tab Bar on Phones (< md), fitted cleanly down to 360px */}
      <nav
        aria-label="Mobile navigation"
        className="fixed right-2 bottom-2 left-2 z-40 md:hidden"
      >
        <div className="pv-glass-strong grid grid-cols-7 rounded-[20px] px-1 py-1.5">
          {STUDENT_NAV_ITEMS.map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={active ? "page" : undefined}
                className={`flex min-w-0 flex-col items-center justify-center gap-0.5 rounded-[12px] px-0.5 py-1 text-[9.5px] font-medium tracking-tight transition ${
                  active ? "text-[var(--pv-accent)]" : "text-[var(--pv-text-muted)]"
                }`}
              >
                {navIcon(item.href)}
                <span className="max-w-full truncate">{item.shortLabel}</span>
              </Link>
            );
          })}
        </div>
      </nav>

      <FloatingAsk />
      <Toast message={toastMessage} onDismiss={dismissToast} />
    </div>
  );
}
