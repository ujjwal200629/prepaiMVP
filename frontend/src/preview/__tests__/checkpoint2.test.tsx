import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import PreviewContentPage from "@/app/preview/content/page";
import PreviewLayout from "@/app/preview/layout";
import PreviewNotesPage from "@/app/preview/notes/page";
import PreviewPracticePage from "@/app/preview/practice/page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/preview/content",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

describe("Checkpoint 2: Content Intelligence, Knowledge Synthesis & Practice", () => {
  it("renders /preview/content with banner, why chosen panel, and YouTube search URLs (no invented IDs)", () => {
    render(
      <PreviewLayout>
        <PreviewContentPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/CONCEPT PREVIEW: simulated data, not yet built/i)).toBeInTheDocument();
    expect(screen.getByText(/Curated Data Analyst Learning Path/i)).toBeInTheDocument();
    expect(screen.getAllByText(/Why this was chosen for Asha/i).length).toBeGreaterThan(0);
    const ytLinks = screen
      .getAllByRole("link", { name: /Open/i })
      .map((el) => el.getAttribute("href") || "");
    expect(ytLinks.some((h) => h.startsWith("https://www.youtube.com/results?search_query="))).toBe(true);
  });

  it("renders /preview/notes with 3 tabs and example response Tutor chips", () => {
    render(
      <PreviewLayout>
        <PreviewNotesPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/CONCEPT PREVIEW: simulated data, not yet built/i)).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Detailed notes/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /One-page revision sheet/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Concept map/i })).toBeInTheDocument();
    expect(screen.getByText("example response")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Interview answer/i }));
    expect(screen.getByText(/silently converting a LEFT JOIN into an INNER JOIN/i)).toBeInTheDocument();
  });

  it("renders /preview/practice with external links disclaimer, SQL Run button, and 4 evidence stages", () => {
    render(
      <PreviewLayout>
        <PreviewPracticePage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/CONCEPT PREVIEW: simulated data, not yet built/i)).toBeInTheDocument();
    expect(screen.getByText(/External completion on third-party sites/i)).toBeInTheDocument();
    expect(screen.getByText(/Four Evidence Stages/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Run SQL \(Example Output\)/i }));
    expect(screen.getByText(/Pre-written Result Table \(Example\)/i)).toBeInTheDocument();
  });
});
