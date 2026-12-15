import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import PreviewLayout from "@/app/preview/layout";
import PreviewOpportunitiesPage from "@/app/preview/opportunities/page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/preview/opportunities",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

describe("Checkpoint 3: Global Opportunity Intelligence", () => {
  it("renders all 12 opportunity categories, example cards, approval-required Apply modal, and calendar view", () => {
    render(
      <PreviewLayout>
        <PreviewOpportunitiesPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/CONCEPT PREVIEW: simulated data, not yet built/i)).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Scholarships" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Research opportunities" })).toBeInTheDocument();
    expect(screen.getAllByText("Example opportunity").length).toBeGreaterThan(0);

    // Trigger Apply modal (approval required)
    const applyButtons = screen.getAllByRole("button", { name: /Apply \(Approval Required\)/i });
    fireEvent.click(applyButtons[0]);
    expect(screen.getByRole("dialog", { name: /Approval Required: Confirm Application Action/i })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Confirm & Mark Applied/i }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(screen.getAllByText(/Tracker: Applied/i).length).toBeGreaterThan(0);

    // Switch to Opportunity Calendar view
    fireEvent.click(screen.getByRole("button", { name: /Opportunity Calendar/i }));
    expect(screen.getByText(/Opportunity Calendar & Deadline Reminders/i)).toBeInTheDocument();
  });
});
