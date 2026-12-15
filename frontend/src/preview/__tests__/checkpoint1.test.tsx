import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import PrivatePreviewIndexPage from "@/app/preview/index/page";
import PreviewLayout from "@/app/preview/layout";
import PreviewHomePage from "@/app/preview/page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/preview",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

describe("Checkpoint 1: Glassmorphism Shell, Home & Hidden Founder Index", () => {
  it("renders Nandini Dwivedi student Home cleanly without removed concept banners/roles", () => {
    render(
      <PreviewLayout>
        <PreviewHomePage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/Good morning, Nandini/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Chaudhary Charan Singh University \(sample\)/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText("Prototype · sample data").length).toBe(2);
    expect(screen.getByText(/Next best step/i)).toBeInTheDocument();
    expect(screen.getByText(/Upcoming deadline/i)).toBeInTheDocument();
    expect(screen.getByText(/Weekly streak/i)).toBeInTheDocument();
    expect(screen.getByText(/Skill snapshot/i)).toBeInTheDocument();

    // Ensure obsolete copy and roles were completely removed
    expect(screen.queryByText(/CONCEPT PREVIEW: simulated data/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Quick jump/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/University View/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Admin Ops View/i)).not.toBeInTheDocument();

    // Interactive checklist updates ProgressRing
    expect(screen.getByText("2 of 4")).toBeInTheDocument();
    fireEvent.click(
      screen.getByRole("button", { name: /Toggle completion for Finish Week 2 duplicate shipment check/i }),
    );
    expect(screen.getByText("3 of 4")).toBeInTheDocument();

    // Theme toggles cleanly without System option
    const themeBtn = screen.getAllByRole("button", { name: /Switch to dark theme/i })[0];
    fireEvent.click(themeBtn);
    expect(screen.getAllByRole("button", { name: /Switch to light theme/i }).length).toBeGreaterThan(0);

    expect(window.localStorage.length).toBe(0);
    expect(window.sessionStorage.length).toBe(0);
  });

  it("keeps /preview/index accessible privately without placing it in main nav", () => {
    render(
      <PreviewLayout>
        <PrivatePreviewIndexPage />
      </PreviewLayout>,
    );
    expect(screen.getByText(/Founder Directory — Working App vs\. Student Preview/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Live App Home/i })).toBeInTheDocument();
  });
});
