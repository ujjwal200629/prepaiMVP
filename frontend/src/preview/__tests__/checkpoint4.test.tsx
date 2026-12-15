import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import PreviewLayout from "@/app/preview/layout";
import PreviewPassportPage from "@/app/preview/passport/page";
import PreviewProjectsPage from "@/app/preview/projects/page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/preview/projects",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

describe("Checkpoint 4: Projects, Career Passport & Floating Ask", () => {
  it("renders /preview/projects with 4-week milestones, Open source tab, and Floating Ask panel", () => {
    render(
      <PreviewLayout>
        <PreviewProjectsPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/Supply Chain Returns & Delivery Analysis/i)).toBeInTheDocument();
    expect(screen.getByText("3 of 8")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Verify total net_inr stays unchanged/i }));
    expect(screen.getByText("4 of 8")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: "Open source" }));
    expect(screen.getByText(/Real beginner issue directories/i)).toBeInTheDocument();

    // Floating Ask button bottom-right opens Q&A chips
    fireEvent.click(screen.getByRole("button", { name: "Open Ask panel" }));
    expect(screen.getByRole("heading", { name: "Ask PrepAI" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Why is SQL hard for me?" }));
    expect(screen.getByText(/right-table conditions move from ON into WHERE/i)).toBeInTheDocument();
  });

  it("renders /preview/passport with all 4 evidence levels and 'Only you decide who sees this'", () => {
    render(
      <PreviewLayout>
        <PreviewPassportPage />
      </PreviewLayout>,
    );

    expect(screen.getByRole("heading", { name: "Demonstrated" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Assessment verified" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Learning completed" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Claimed" })).toBeInTheDocument();
    expect(screen.getAllByText(/Only you decide who sees this/i).length).toBeGreaterThan(0);
  });
});
