import { afterEach, describe, expect, it, vi } from "vitest";

import { readFitmentConfig } from "./fitmentConfig";
import { buildShareUrl, parseShareParams } from "./shareableUrl";

describe("share links", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("bring a build back as it was, arms included", () => {
    vi.stubGlobal("window", { location: { origin: "https://example.com" } });
    const config = readFitmentConfig({
      model: "na",
      settings: { frontCamberDeg: -4 },
      arms: { front: "upperArms", rear: "nbUprights" },
    });
    expect(parseShareParams(new URL(buildShareUrl(config)).searchParams)).toEqual(config);
  });

  it("open on stock arms when made before there were arms, or damaged", () => {
    const stock = { front: "stock", rear: "stock" };
    expect(parseShareParams(new URLSearchParams("model=na"))?.arms).toEqual(stock);
    expect(parseShareParams(new URLSearchParams("model=na&arms={"))?.arms).toEqual(stock);
  });
});
