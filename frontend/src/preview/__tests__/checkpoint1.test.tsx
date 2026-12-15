import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import PreviewDashboardPage from "@/app/preview/dashboard/page";
import PreviewLayout from "@/app/preview/layout";
import PreviewIndexPage from "@/app/preview/page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/preview/dashboard",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

describe("Checkpoint 1: Preview Shell, Index Legend & Asha's Dashboard", () => {
  it("renders persistent CONCEPT PREVIEW banner and Working vs Concept legend on /preview", () => {
    render(
      <PreviewLayout>
        <PreviewIndexPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/CONCEPT PREVIEW: simulated data, not yet built/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Working today/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Concept/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/PrepAI Product Map: Working Today vs\. Concept Preview/i)).toBeInTheDocument();
  });

  it("renders Asha Verma dashboard with Orchestrator card, notifications, and in-memory checklist state", () => {
    render(
      <PreviewLayout>
        <PreviewDashboardPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/CONCEPT PREVIEW: simulated data, not yet built/i)).toBeInTheDocument();
    expect(screen.getByText(/Asha's Day — Data Analyst Track/i)).toBeInTheDocument();
    expect(screen.getByText(/Orchestrator: Why Today's Order\?/i)).toBeInTheDocument();
    expect(screen.getByText(/Notifications & Guardrails/i)).toBeInTheDocument();
    expect(screen.getByText("1 / 5")).toBeInTheDocument();

    const markButtons = screen.getAllByRole("button", { name: /Mark done/i });
    fireEvent.click(markButtons[0]);
    expect(screen.getByText("2 / 5")).toBeInTheDocument();
    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
  });
});
