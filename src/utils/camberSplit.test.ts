import { describe, expect, it } from "vitest";

import { DEFAULT_SETTINGS } from "@/constants/defaultSettings";
import type { CarModel } from "@/types/car";
import type { Settings, Stance } from "@/types/settings";
import { followRideHeight } from "./camberFollow";
import { lowerCamberDeg, upperCamberDeg, withCamber, withLowerCamber, withUpperCamber } from "./camberSplit";
import { camberFromRideHeight } from "./suspensionGeometry";

const setTo = (frontCamberDeg: number, frontUpperCamberDeg: number, model: CarModel = "na"): Stance => ({
  model,
  settings: { ...DEFAULT_SETTINGS, frontCamberDeg, frontUpperCamberDeg },
});
const after = (stance: Stance, patch: Partial<Settings>): Stance => ({
  ...stance,
  settings: { ...stance.settings, ...patch },
});
const split = (stance: Stance) => [lowerCamberDeg(stance, "front"), upperCamberDeg(stance, "front")];

describe("camber split between the arms", () => {
  it("moves one arm without the other", () => {
    const start = setTo(-3.5, -2);
    expect(split(after(start, withUpperCamber(start, "front", -6)))).toEqual([-1.5, -6]);
    expect(split(after(start, withLowerCamber(start, "front", -4)))).toEqual([-4, -2]);
  });

  it("lets either arm reach -20 but not the two together", () => {
    const flat = setTo(0, 0);
    expect(split(after(flat, withUpperCamber(flat, "front", -20)))).toEqual([0, -20]);
    expect(split(after(flat, withLowerCamber(flat, "front", -20)))).toEqual([-20, 0]);
    const both = setTo(-15, -5);
    expect(split(after(both, withUpperCamber(both, "front", -20)))).toEqual([-10, -10]);
    expect(split(after(both, withLowerCamber(both, "front", -20)))).toEqual([-15, -5]);
  });

  it("sets the everyday camber at the lower arms until they run out", () => {
    const start = setTo(-3.5, -2);
    expect(split(after(start, withCamber(start, "front", -5)))).toEqual([-3, -2]);
    expect(split(after(start, withCamber(start, "front", 0)))).toEqual([1, -1]);
  });

  it("puts it all on the lower arms of cars with no upper ones to set", () => {
    expect(split(setTo(-5, -3, "nd"))).toEqual([-5, 0]);
  });

  it("keeps the upper arms' share when the car is lowered", () => {
    const start = setTo(DEFAULT_SETTINGS.frontCamberDeg - 2, -2);
    const lowered = after(start, { rideHeightFrontFt: -2.8 });
    const settings = followRideHeight(start, lowered);
    expect(settings.frontCamberDeg).toBeCloseTo(camberFromRideHeight("na", "front", -2.8) - 2, 6);
  });
});
