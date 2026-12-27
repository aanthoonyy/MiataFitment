import { afterEach, describe, expect, it, vi } from "vitest";

import { readFitmentConfig } from "./fitmentConfig";
import { buildShareUrl, parseShareParams } from "./shareableUrl";

describe("share links", () => {
  afterEach(() => vi.unstubAllGlobals());

  it("bring a build back as it was, upper arms included", () => {
    vi.stubGlobal("window", { location: { origin: "https://example.com" } });
    const config = readFitmentConfig({
      model: "na",
      settings: { frontCamberDeg: -4, frontUpperCamberDeg: -2.5 },
    });
    expect(parseShareParams(new URL(buildShareUrl(config)).searchParams)).toEqual(config);
  });
});
