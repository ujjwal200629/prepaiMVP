import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import PreviewInterviewPage from "@/app/preview/interview/page";
import PreviewLayout from "@/app/preview/layout";

vi.mock("next/navigation", () => ({
  usePathname: () => "/preview/interview",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

describe("Checkpoint 5: Voice Interview Room (Scripted Web Speech)", () => {
  it("renders consent panel, typed fallback, keyword follow-up, and 6-dimension example report", () => {
    render(
      <PreviewLayout>
        <PreviewInterviewPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/CONCEPT PREVIEW: simulated data, not yet built/i)).toBeInTheDocument();
    expect(screen.getByText("Concept: scripted demo interview")).toBeInTheDocument();
    expect(screen.getByText(/Microphone & Browser Speech Consent/i)).toBeInTheDocument();

    const input = screen.getByLabelText(/Live Editable Transcript \/ Typed Fallback Answer/i);
    fireEvent.change(input, {
      target: { value: "Placing a filter on the right table in WHERE removes unmatched NULL rows like an INNER JOIN." },
    });
    fireEvent.click(screen.getByRole("button", { name: /Submit Answer & Continue/i }));

    expect(screen.getByText(/Keyword-Based Follow-Up Prompt:/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Skip to example 6-dimension report/i }));
    expect(screen.getByText("example report")).toBeInTheDocument();
    expect(screen.getByText(/Accent, speaking speed, hesitation pauses, and fluency are/i)).toBeInTheDocument();
    expect(screen.getByText(/Conceptual understanding/i)).toBeInTheDocument();
    expect(screen.getByText(/Communication clarity/i)).toBeInTheDocument();
  });
});
