import { render } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import PreviewVideoInterviewPage from "@/app/preview/interview/page";
import PreviewLayout from "@/app/preview/layout";
import PreviewLearnPage from "@/app/preview/learn/page";
import PreviewOpportunitiesPage from "@/app/preview/opportunities/page";
import PreviewHomePage from "@/app/preview/page";
import PreviewPassportPage from "@/app/preview/passport/page";
import PreviewPracticePage from "@/app/preview/practice/page";
import PreviewProjectsPage from "@/app/preview/projects/page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/preview",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

const FORBIDDEN_PATTERNS = [
  /CONCEPT PREVIEW: simulated data/i,
  /Sample university and student\. Recommendations and interview questions are scripted in this prototype\./i,
  /\bAgent\s*[1-6]\b/i,
  /\borchestrator\b/i,
  /rules engine/i,
  /activity log/i,
  /University view/i,
  /Admin view/i,
  /\bAI says\b/i,
  /\bAI-generated\b/i,
  /Quick jump/i,
];

describe("Checkpoint 6: Polish & Honesty Guardrails Across All 7 Student Routes", () => {
  const routes = [
    { name: "Home", element: <PreviewHomePage /> },
    { name: "Learn", element: <PreviewLearnPage /> },
    { name: "Practice", element: <PreviewPracticePage /> },
    { name: "Opportunities", element: <PreviewOpportunitiesPage /> },
    { name: "Projects", element: <PreviewProjectsPage /> },
    { name: "Interview", element: <PreviewVideoInterviewPage /> },
    { name: "Career Passport", element: <PreviewPassportPage /> },
  ];

  it("enforces zero removed jargon/banners/AI-claims and discreet Prototype chip on every student route", () => {
    for (const route of routes) {
      const { container, unmount } = render(<PreviewLayout>{route.element}</PreviewLayout>);
      const text = container.textContent ?? "";
      expect(text, `${route.name} should show Prototype · sample data`).toContain("Prototype · sample data");
      expect(text, `${route.name} should reference Nandini Dwivedi`).toContain("Nandini Dwivedi");
      expect(text, `${route.name} should reference Final year B.Tech IT`).toContain("Final year B.Tech IT");
      for (const pat of FORBIDDEN_PATTERNS) {
        expect(text, `${route.name} unexpectedly matched ${pat}`).not.toMatch(pat);
      }
      unmount();
    }
  });
});
