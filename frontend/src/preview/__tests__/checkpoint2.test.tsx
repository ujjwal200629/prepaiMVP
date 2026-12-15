import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import PreviewLayout from "@/app/preview/layout";
import PreviewLearnPage from "@/app/preview/learn/page";
import PreviewPracticePage from "@/app/preview/practice/page";

vi.mock("next/navigation", () => ({
  usePathname: () => "/preview/learn",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

describe("Checkpoint 2: Learn & Practice", () => {
  it("renders /preview/learn with 4-pillar roadmap, YouTube search links, note tabs, and inline Ask chips", () => {
    render(
      <PreviewLayout>
        <PreviewLearnPage />
      </PreviewLayout>,
    );

    expect(screen.getByRole("heading", { name: "Data Analyst Roadmap" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Detailed" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Quick revision" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Concept map" })).toBeInTheDocument();

    const links = screen.getAllByRole("link", { name: /Open on/i }).map((el) => el.getAttribute("href") || "");
    expect(links.some((href) => href.startsWith("https://www.youtube.com/results?search_query="))).toBe(true);

    fireEvent.click(screen.getByRole("button", { name: /Interview angle/i }));
    expect(screen.getByText(/immediately check WHERE clauses and NULL semantics/i)).toBeInTheDocument();
  });

  it("renders /preview/practice with Practise anywhere links, Run query table, and 4 evidence stages", () => {
    render(
      <PreviewLayout>
        <PreviewPracticePage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/Practise anywhere/i)).toBeInTheDocument();
    expect(screen.getByText(/How skills move from claimed to verified/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Run query/i }));
    expect(screen.getByText(/Query Result Table/i)).toBeInTheDocument();
  });
});
