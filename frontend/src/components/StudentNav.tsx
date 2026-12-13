"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { href: "/student/dashboard", label: "Today's Plan" },
  { href: "/student/diagnostic", label: "Baseline Diagnostic" },
  { href: "/student/roadmap", label: "Roadmap & Checks" },
  { href: "/student/goal", label: "Goal & Daily Budget" },
  { href: "/student/consent", label: "Privacy & Consent" },
] as const;

export function StudentNav() {
  const pathname = usePathname();

  return (
    <nav aria-label="Student portal navigation" className="mb-5 flex flex-wrap gap-2">
      {NAV_ITEMS.map((item) => {
        const active =
          item.href === "/student/diagnostic"
            ? pathname.startsWith("/student/diagnostic")
            : pathname === item.href;
        return (
          <Link
            key={item.href}
            href={item.href}
            aria-current={active ? "page" : undefined}
            className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition-colors ${
              active
                ? "bg-blue-700 text-white"
                : "border border-slate-300 bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}
