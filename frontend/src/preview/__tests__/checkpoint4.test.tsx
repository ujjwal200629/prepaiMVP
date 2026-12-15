import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import PreviewLayout from "@/app/preview/layout";
import PreviewMentorPage from "@/app/preview/mentor/page";
import PreviewPassportPage from "@/app/preview/passport/page";
import PreviewProjectsPage from "@/app/preview/projects/page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/preview/projects",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

describe("Checkpoint 4: Projects/OSS, Career Passport & Mentor/Activity", () => {
  it("renders /preview/projects with 4-week milestones, example feedback, and real OSS links", () => {
    render(
      <PreviewLayout>
        <PreviewProjectsPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/CONCEPT PREVIEW: simulated data, not yet built/i)).toBeInTheDocument();
    expect(screen.getByText(/4-Week Monthly Project & Open-Source Pathways/i)).toBeInTheDocument();
    expect(screen.getByText("example feedback")).toBeInTheDocument();
    expect(screen.getByText(/3 \/ 8/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Push clean reconciliation SQL scripts/i }));
    expect(screen.getByText(/4 \/ 8/i)).toBeInTheDocument();
  });

  it("renders /preview/passport with 4 evidence stages and student sharing toggles", () => {
    render(
      <PreviewLayout>
        <PreviewPassportPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/CONCEPT PREVIEW: simulated data, not yet built/i)).toBeInTheDocument();
    expect(screen.getByText(/Stage: Assessment Verified/i)).toBeInTheDocument();
    expect(screen.getByText(/Stage: Self-Reported/i)).toBeInTheDocument();
    expect(screen.getByText(/Student-Controlled Sharing/i)).toBeInTheDocument();
    expect(screen.getByText(/Concept: scripted demo interview/i)).toBeInTheDocument();
  });

  it("renders /preview/mentor with Q&A chips and all 6 agents activity log", () => {
    render(
      <PreviewLayout>
        <PreviewMentorPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/CONCEPT PREVIEW: simulated data, not yet built/i)).toBeInTheDocument();
    expect(screen.getByText(/Agent Activity Centre \(All 6 Workflows\)/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /What should I learn next\?/i }));
    expect(screen.getAllByText("example response").length).toBeGreaterThanOrEqual(2);
  });
});
