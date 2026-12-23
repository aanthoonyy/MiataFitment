import { describe, expect, it } from "vitest";

import { SETTING_RANGES } from "@/constants/settingRanges";
import { DEFAULT_SETTINGS } from "@/constants/defaultSettings";
import type { Settings } from "@/types/settings";
import { readFitmentConfig } from "./fitmentConfig";

const KEYS = Object.keys(DEFAULT_SETTINGS) as (keyof Settings)[];
const settingsAt = (value: unknown) =>
  readFitmentConfig({ settings: Object.fromEntries(KEYS.map((key) => [key, value])) }).settings;

describe("readFitmentConfig", () => {
  it.each(KEYS)("keeps %s within its range", (key) => {
    expect(settingsAt(1e12)[key]).toBe(SETTING_RANGES[key].max);
    expect(settingsAt(-1e12)[key]).toBe(SETTING_RANGES[key].min);
  });

  it("leaves the stock settings exactly as they are", () => {
    expect(readFitmentConfig({ settings: DEFAULT_SETTINGS }).settings).toEqual(DEFAULT_SETTINGS);
  });

  it.each([null, "text", "", NaN, {}, []])("falls back to stock for %j", (value) => {
    expect(settingsAt(value)).toEqual(DEFAULT_SETTINGS);
  });

  it.each([null, undefined, 7, "text", []])("reads %j as a stock NA", (input) => {
    expect(readFitmentConfig(input)).toMatchObject({ model: "na", settings: DEFAULT_SETTINGS });
  });

  it("keeps the arms that fit each axle and puts the rest back to stock", () => {
    const arms = { front: "longBallJoints", rear: "longBallJoints" };
    expect(readFitmentConfig({ arms }).arms).toEqual({ front: "longBallJoints", rear: "stock" });
    expect(readFitmentConfig({ arms: "text" }).arms).toEqual({ front: "stock", rear: "stock" });
  });

  it.each(["nb", "nb2"])("keeps a saved %s, with its stock parts", (model) => {
    expect(readFitmentConfig({ model })).toMatchObject({ model, appearance: { parts: { bumperFront: "stock" } } });
  });
});
