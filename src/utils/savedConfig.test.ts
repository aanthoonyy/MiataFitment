import { describe, expect, it } from "vitest";

import { STRINGS } from "@/i18n/strings";
import { payloadToPreview } from "./garagePayload";
import { readSavedConfigs } from "./savedConfig";

describe("readSavedConfigs", () => {
  it("reads a stored build and a database row alike", () => {
    const payload = { model: "nb" };
    expect(
      readSavedConfigs([
        { id: "a", name: "Local", updatedAt: "2026-01-01", payload },
        { id: 7, name: "Account", updated_at: "2026-01-02", payload },
      ]),
    ).toEqual([
      { id: "a", name: "Local", updatedAt: "2026-01-01", payload },
      { id: "7", name: "Account", updatedAt: "2026-01-02", payload },
    ]);
  });

  it("names a build that lost its name", () => {
    expect(readSavedConfigs([{ id: "a" }])[0]?.name).toBe(STRINGS.garage.untitled);
  });

  it("drops what it cannot identify", () => {
    expect(readSavedConfigs([null, 3, "text", [], {}, { name: "No id" }])).toEqual([]);
    expect(readSavedConfigs({ id: "not a list" })).toEqual([]);
  });

  it.each([null, undefined, 3, "text", { settings: null }])("previews a %j payload without throwing", (payload) => {
    expect(() => payloadToPreview(payload)).not.toThrow();
  });
});
