import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import PreviewVideoInterviewPage from "@/app/preview/interview/page";
import PreviewLayout from "@/app/preview/layout";

vi.mock("next/navigation", () => ({
  usePathname: () => "/preview/interview",
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

describe("Checkpoint 5: Chrome/Edge Video Interview Room", () => {
  it("renders pre-join consent & device check, joins video call with fallback/controls, and displays 6-dimension report", () => {
    render(
      <PreviewLayout>
        <PreviewVideoInterviewPage />
      </PreviewLayout>,
    );

    expect(screen.getByText(/Your browser's speech recognition may process audio/i)).toBeInTheDocument();
    expect(screen.getByText(/Your camera stays on this device/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Join interview" }));
    expect(screen.getByText(/Question 1 of 6/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Repeat question/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Skip question/i })).toBeInTheDocument();

    // Type fallback available when SpeechRecognition unavailable (jsdom)
    const input = screen.getByLabelText("Typed interview answer");
    fireEvent.change(input, {
      target: { value: "I focus on SQL queries, Excel hygiene, and data analysis projects." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Submit answer" }));
    expect(screen.getByText(/Question 2 of 6/i)).toBeInTheDocument();

    // End interview shows 6 dimensions & fairness guarantee
    fireEvent.click(screen.getByRole("button", { name: /End interview/i }));
    expect(screen.getByText(/Interview feedback/i)).toBeInTheDocument();
    expect(screen.getByText(/Accent and speaking speed are never scored as ability/i)).toBeInTheDocument();
    expect(screen.getByText("Conceptual understanding")).toBeInTheDocument();
    expect(screen.getByText("Communication clarity")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /View transcript/i }));
    expect(screen.getByText(/I focus on SQL queries/i)).toBeInTheDocument();
  });
});
