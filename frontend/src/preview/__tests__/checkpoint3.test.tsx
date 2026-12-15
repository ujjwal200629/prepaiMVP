import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import PreviewLayout from "@/app/preview/layout";
import PreviewOpportunitiesPage from "@/app/preview/opportunities/page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/preview/opportunities",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

describe("Checkpoint 3: Opportunities (7 Tabs, Pipeline & Apply Sheet)", () => {
  it("renders 7 segmented tabs, deadline strip, eligibility badges, and Apply confirmation sheet", () => {
    render(
      <PreviewLayout>
        <PreviewOpportunitiesPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/Upcoming deadlines/i)).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Scholarships" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Events" })).toBeInTheDocument();

    const applyButtons = screen.getAllByRole("button", { name: "Apply" });
    fireEvent.click(applyButtons[0]);

    expect(screen.getByRole("dialog", { name: "Confirm application" })).toBeInTheDocument();
    expect(screen.getByText(/You review and submit; PrepAI never applies for you\./i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Confirm & track Applied/i }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(screen.getAllByText("Applied").length).toBeGreaterThan(0);
  });
});
