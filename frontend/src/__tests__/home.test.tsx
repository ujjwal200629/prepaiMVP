import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import HomePage from "../app/page";

describe("HomePage (Slice 1.1 shell)", () => {
  it("renders Data Analyst MVP track and visible SIMULATED shell badge", () => {
    render(<HomePage />);

    expect(screen.getByText(/PrepAI/i)).toBeInTheDocument();
    expect(screen.getByText(/Data Analyst/i)).toBeInTheDocument();
    expect(screen.getAllByText(/SIMULATED/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Student Portal/i)).toBeInTheDocument();
    expect(screen.getByText(/University Portal/i)).toBeInTheDocument();
    expect(screen.getByText(/Super Admin Portal/i)).toBeInTheDocument();
  });
});
