import { describe, expect, it } from "vitest";
import nextConfig from "../../next.config";

describe("next.config.ts proxy rules", () => {
  it("rewrites only /api/:path* to backend and does not proxy root or non-/api routes", async () => {
    const rules = await nextConfig.rewrites?.();
    expect(Array.isArray(rules)).toBe(true);
    expect(rules).toEqual([
      {
        source: "/api/:path*",
        destination: "http://127.0.0.1:8000/api/:path*",
      },
    ]);
  });
});
