"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState, type ReactNode } from "react";
import {
  IconBadgeCheck,
  IconBook,
  IconBuilding,
  IconCompass,
  IconFolderGit,
  IconGlobe,
  IconGrid,
  IconMenu,
  IconMic,
  IconMoon,
  IconSearch,
  IconShield,
  IconSpark,
  IconSun,
  IconTerminal,
  IconX,
} from "@/preview/components/Icons";
import {
  PHONE_PRIMARY_NAV_HREFS,
  PREVIEW_NAV_ITEMS,
  type PreviewRole,
} from "@/preview/data/navigation";
import { usePreviewState } from "@/preview/state/PreviewStateContext";

function navIcon(href: string) {
  const cls = "h-4 w-4 shrink-0";
  switch (href) {
    case "/preview":
      return <IconGrid className={cls} />;
    case "/preview/dashboard":
      return <IconCompass className={cls} />;
    case "/preview/content":
      return <IconBook className={cls} />;
    case "/preview/notes":
      return <IconSpark className={cls} />;
    case "/preview/practice":
      return <IconTerminal className={cls} />;
    case "/preview/opportunities":
      return <IconGlobe className={cls} />;
    case "/preview/projects":
      return <IconFolderGit className={cls} />;
    case "/preview/interview":
      return <IconMic className={cls} />;
    case "/preview/passport":
      return <IconBadgeCheck className={cls} />;
    case "/preview/mentor":
      return <IconSpark className={cls} />;
    case "/preview/university":
      return <IconBuilding className={cls} />;
    case "/preview/admin":
      return <IconShield className={cls} />;
    default:
      return <IconGrid className={cls} />;
  }
}

export function PreviewShell({ children }: { children: ReactNode }) {
  const pathname = usePathname() || "/preview";
  const router = useRouter();
  const { theme, cycleTheme, role, setRole, toast, dismissToast, notify } = usePreviewState();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const currentNav = PREVIEW_NAV_ITEMS.find((n) => n.href === pathname) ?? PREVIEW_NAV_ITEMS[0];
  const phoneNavItems = PREVIEW_NAV_ITEMS.filter((item) =>
    (PHONE_PRIMARY_NAV_HREFS as readonly string[]).includes(item.href),
  );

  function handleRoleSwitch(nextRole: PreviewRole) {
    setRole(nextRole);
    if (nextRole === "student" && (pathname === "/preview/university" || pathname === "/preview/admin")) {
      router.push("/preview/dashboard");
    } else if (nextRole === "university") {
      router.push("/preview/university");
    } else if (nextRole === "admin") {
      router.push("/preview/admin");
    }
    notify(`Switched preview perspective to ${nextRole} concept view.`, "info");
  }

  return (
    <div data-theme={theme} className="preview-root min-h-screen pb-20 md:pb-0">
      {/* Persistent Honesty Banner on EVERY preview screen */}
      <div
        role="region"
        aria-label="Concept preview disclaimer"
        className="sticky top-0 z-40 border-b border-[var(--pv-warning-border)] bg-[var(--pv-warning-soft)] px-4 py-2 text-center text-xs font-bold tracking-wide text-[var(--pv-warning)]"
      >
        CONCEPT PREVIEW: simulated data, not yet built
      </div>

      <div className="mx-auto flex max-w-[1440px]">
        {/* Desktop Sidebar Navigation */}
        <aside
          aria-label="Concept preview navigation"
          className="hidden w-64 shrink-0 border-r border-[var(--pv-border)] bg-[var(--pv-surface)] md:sticky md:top-9 md:flex md:h-[calc(100vh-2.25rem)] md:flex-col md:justify-between md:overflow-y-auto md:p-4"
        >
          <div>
            <div className="flex items-center justify-between gap-2 border-b border-[var(--pv-border)] pb-3">
              <Link href="/preview" className="text-base font-bold tracking-tight text-[var(--pv-text)]">
                PrepAI <span className="text-[var(--pv-accent)]">Concept</span>
              </Link>
              <Link
                href="/"
                className="rounded-md border border-[var(--pv-border)] px-2 py-0.5 text-[11px] font-semibold text-[var(--pv-text-muted)] hover:bg-[var(--pv-surface-2)]"
              >
                Real App
              </Link>
            </div>

            <div className="mt-3 rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)] px-3 py-2 text-[11px]">
              <p className="font-semibold text-[var(--pv-text)]">Asha Verma (Example Profile)</p>
              <p className="text-[var(--pv-text-muted)]">Data Analyst Track · Simulated</p>
            </div>

            <nav aria-label="Sidebar links" className="mt-4 space-y-1">
              {PREVIEW_NAV_ITEMS.map((item) => {
                const active = pathname === item.href;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    className={`flex items-center justify-between gap-2 rounded-[var(--pv-radius-md)] px-2.5 py-2 text-xs font-medium transition ${
                      active
                        ? "bg-[var(--pv-accent-soft)] font-semibold text-[var(--pv-accent-text)]"
                        : "text-[var(--pv-text-muted)] hover:bg-[var(--pv-surface-2)] hover:text-[var(--pv-text)]"
                    }`}
                  >
                    <span className="flex items-center gap-2">
                      {navIcon(item.href)}
                      <span>{item.label}</span>
                    </span>
                    <span className="text-[10px] opacity-75">{item.tag}</span>
                  </Link>
                );
              })}
            </nav>
          </div>

          <p className="mt-6 border-t border-[var(--pv-border)] pt-3 text-[11px] leading-relaxed text-[var(--pv-text-subtle)]">
            In-memory state only. No API calls, no database, no localStorage.
          </p>
        </aside>

        {/* Main Content Column */}
        <div className="flex min-w-0 flex-1 flex-col">
          {/* Sticky Top Bar */}
          <div className="sticky top-9 z-30 flex flex-wrap items-center justify-between gap-2 border-b border-[var(--pv-border)] bg-[var(--pv-surface)]/95 px-4 py-2.5 backdrop-blur-xs sm:px-6">
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setMobileMenuOpen((v) => !v)}
                aria-label="Open full preview menu"
                aria-expanded={mobileMenuOpen}
                className="inline-flex items-center justify-center rounded-md border border-[var(--pv-border)] p-1.5 text-[var(--pv-text)] md:hidden"
              >
                {mobileMenuOpen ? <IconX className="h-4 w-4" /> : <IconMenu className="h-4 w-4" />}
              </button>

              <nav aria-label="Breadcrumb" className="flex items-center gap-1.5 text-xs text-[var(--pv-text-muted)]">
                <Link href="/preview" className="font-medium hover:text-[var(--pv-text)]">
                  Preview
                </Link>
                <span aria-hidden="true">/</span>
                <span className="font-semibold text-[var(--pv-text)]">{currentNav.label}</span>
              </nav>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() =>
                  notify("Search / Command bar is a non-functional visual concept in this preview.", "info")
                }
                title="Non-functional command bar concept"
                aria-label="Search command preview (non-functional)"
                className="hidden items-center gap-2 rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)] px-2.5 py-1.5 text-xs text-[var(--pv-text-muted)] hover:text-[var(--pv-text)] sm:inline-flex"
              >
                <IconSearch className="h-3.5 w-3.5" />
                <span>Quick jump (Concept — disabled)</span>
              </button>

              {/* Role Switcher */}
              <div
                role="group"
                aria-label="Concept role switcher"
                className="inline-flex rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface-2)] p-0.5 text-[11px]"
              >
                {(
                  [
                    { id: "student", label: "Student" },
                    { id: "university", label: "University" },
                    { id: "admin", label: "Admin" },
                  ] as const
                ).map((item) => {
                  const active = role === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => handleRoleSwitch(item.id)}
                      aria-pressed={active}
                      className={`rounded-[6px] px-2.5 py-1 font-semibold transition ${
                        active
                          ? "bg-[var(--pv-surface)] text-[var(--pv-accent)] shadow-xs"
                          : "text-[var(--pv-text-muted)] hover:text-[var(--pv-text)]"
                      }`}
                    >
                      {item.label}
                    </button>
                  );
                })}
              </div>

              {/* Manual Light / Dark / System Theme Toggle */}
              <button
                type="button"
                onClick={cycleTheme}
                aria-label={`Theme mode: ${theme}. Click to cycle.`}
                title={`Theme: ${theme}`}
                className="inline-flex items-center gap-1 rounded-[var(--pv-radius-md)] border border-[var(--pv-border)] bg-[var(--pv-surface)] px-2.5 py-1.5 text-xs font-medium text-[var(--pv-text)] hover:bg-[var(--pv-surface-2)]"
              >
                {theme === "dark" ? <IconMoon className="h-3.5 w-3.5" /> : <IconSun className="h-3.5 w-3.5" />}
                <span className="capitalize">{theme}</span>
              </button>
            </div>
          </div>

          {/* Mobile Drawer Menu */}
          {mobileMenuOpen && (
            <div className="border-b border-[var(--pv-border)] bg-[var(--pv-surface)] p-3 md:hidden">
              <div className="grid grid-cols-2 gap-1.5">
                {PREVIEW_NAV_ITEMS.map((item) => {
                  const active = pathname === item.href;
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      onClick={() => setMobileMenuOpen(false)}
                      className={`flex items-center gap-2 rounded-md border px-2.5 py-2 text-xs font-medium ${
                        active
                          ? "border-[var(--pv-accent)] bg-[var(--pv-accent-soft)] text-[var(--pv-accent-text)]"
                          : "border-[var(--pv-border)] text-[var(--pv-text-muted)]"
                      }`}
                    >
                      {navIcon(item.href)}
                      <span className="truncate">{item.label}</span>
                    </Link>
                  );
                })}
              </div>
              <div className="mt-2 flex justify-end">
                <Link
                  href="/"
                  onClick={() => setMobileMenuOpen(false)}
                  className="text-xs font-semibold text-[var(--pv-accent)] underline"
                >
                  Open Working App Home →
                </Link>
              </div>
            </div>
          )}

          {/* Page Content */}
          <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-6 sm:px-6">{children}</main>
        </div>
      </div>

      {/* Collapsible Mobile Bottom Navigation Bar */}
      <nav
        aria-label="Mobile bottom navigation"
        className="fixed right-0 bottom-0 left-0 z-30 flex items-center justify-around border-t border-[var(--pv-border)] bg-[var(--pv-surface)] px-1 py-1.5 md:hidden"
      >
        {phoneNavItems.map((item) => {
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              aria-current={active ? "page" : undefined}
              className={`flex flex-col items-center gap-0.5 rounded-md px-2 py-1 text-[10px] font-medium ${
                active ? "text-[var(--pv-accent)]" : "text-[var(--pv-text-muted)]"
              }`}
            >
              {navIcon(item.href)}
              <span>{item.shortLabel}</span>
            </Link>
          );
        })}
      </nav>

      {/* Live Toast Region */}
      <div aria-live="polite" className="fixed right-4 bottom-20 z-50 max-w-sm md:bottom-4">
        {toast && (
          <div className="preview-card flex items-center gap-3 border-[var(--pv-accent)]/40 bg-[var(--pv-surface-elevated)] px-3.5 py-2.5 text-xs shadow-lg">
            <span className="font-medium text-[var(--pv-text)]">{toast.message}</span>
            <button
              type="button"
              onClick={dismissToast}
              aria-label="Dismiss notification"
              className="rounded px-1.5 py-0.5 text-[11px] font-semibold text-[var(--pv-text-muted)] hover:bg-[var(--pv-surface-2)]"
            >
              Dismiss
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
