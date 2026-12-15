import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import PreviewAdminPage from "@/app/preview/admin/page";
import PreviewLayout from "@/app/preview/layout";
import PreviewUniversityPage from "@/app/preview/university/page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/preview/university",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

describe("Checkpoint 6: University & Admin Concept Views", () => {
  it("renders /preview/university with privacy suppression labels and readiness bands (no single score)", () => {
    render(
      <PreviewLayout>
        <PreviewUniversityPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/CONCEPT PREVIEW: simulated data, not yet built/i)).toBeInTheDocument();
    expect(screen.getByText(/No Single Readiness Score/i)).toBeInTheDocument();
    expect(screen.getAllByText("hidden to protect privacy").length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText(/Cohort Skill Band Distribution/i)).toBeInTheDocument();
  });

  it("renders /preview/admin with verification queue interaction, agent config, illustrative AI costs, and audit log", () => {
    render(
      <PreviewLayout>
        <PreviewAdminPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/CONCEPT PREVIEW: simulated data, not yet built/i)).toBeInTheDocument();
    expect(screen.getByText(/Content & Opportunity Verification Queue/i)).toBeInTheDocument();
    expect(screen.getByText(/AI Cost Monitor \(Illustrative\)/i)).toBeInTheDocument();
    expect(screen.getByText(/Platform Audit Log \(Example\)/i)).toBeInTheDocument();

    const approveBtns = screen.getAllByRole("button", { name: /Mark Approved \(Example\)/i });
    fireEvent.click(approveBtns[0]);
    expect(screen.getAllByText("Approved (Example)").length).toBeGreaterThan(0);
  });
});
