import { describe, expect, it } from "vitest";

import { DEFAULT_SETTINGS } from "@/constants/defaultSettings";
import { AXLES, CAR_MODELS, CORNERS, WHEEL_POSITION, cornerAnchor, isLeft } from "@/constants/wheelPositions";
import type { CarModel, WheelPosition } from "@/types/car";
import type { Settings } from "@/types/settings";
import { bounceCornerRotation } from "@/utils/bounceFrame";
import { CAMBER_RANGE, camberFromRideHeight, STOCK_RIDE_HEIGHT } from "@/utils/suspensionGeometry";
import { feetToInches, inchesToFeet, inchesToMm, mmToFeet } from "@/utils/unitConversions";
import { calculateWheelPosition } from "./wheelPositionCalculator";

const atCamber = (camberDeg: number, rideHeightFt = STOCK_RIDE_HEIGHT): Settings => ({
  ...DEFAULT_SETTINGS,
  frontCamberDeg: camberDeg,
  rearCamberDeg: camberDeg,
  rideHeightFrontFt: rideHeightFt,
  rideHeightRearFt: rideHeightFt,
});

/** How far outboard camber alone has carried the wheel. */
function shiftMm(corner: WheelPosition, settings: Settings, model: CarModel): number {
  const side = isLeft(corner) ? 1 : -1;
  const unshiftedFt = side * cornerAnchor(model, corner).z - mmToFeet(DEFAULT_SETTINGS.frontWheelOffsetMm);
  const { position } = calculateWheelPosition(corner, settings, model);
  return inchesToMm(feetToInches(side * position.z - unshiftedFt));
}

describe("calculateWheelPosition", () => {
  it.each(CAR_MODELS)("leaves the hubs of a stock %s where the factory track puts them", (model) => {
    for (const corner of CORNERS) expect(shiftMm(corner, DEFAULT_SETTINGS, model)).toBeCloseTo(0, 6);
  });

  it.each(CAR_MODELS)("leaves the hubs alone on a %s that was only lowered", (model) => {
    const loweredFt = STOCK_RIDE_HEIGHT + inchesToFeet(2.5);
    const settings: Settings = {
      ...atCamber(0, loweredFt),
      frontCamberDeg: camberFromRideHeight(model, "front", loweredFt),
      rearCamberDeg: camberFromRideHeight(model, "rear", loweredFt),
    };
    for (const corner of CORNERS) expect(shiftMm(corner, settings, model)).toBeCloseTo(0, 6);
  });

  it("swings the hub out about the upper ball joint", () => {
    // 123 mm of upright times the sines of 10 and 0.5 degrees.
    expect(shiftMm(WHEEL_POSITION.FRONT_LEFT, atCamber(-10), "na")).toBeCloseTo(20.3, 1);
  });

  it("moves both sides outboard by the same amount", () => {
    const settings = atCamber(-5);
    const left = shiftMm(WHEEL_POSITION.REAR_LEFT, settings, "nb");
    expect(left).toBeGreaterThan(0);
    expect(shiftMm(WHEEL_POSITION.REAR_RIGHT, settings, "nb")).toBeCloseTo(left, 6);
  });

  it("moves the hub steadily further out as camber is added", () => {
    const shifts = [1, 0, -1.5, -3, -5, -10, CAMBER_RANGE.min].map((camberDeg) =>
      shiftMm(WHEEL_POSITION.FRONT_LEFT, atCamber(camberDeg), "nd"),
    );
    expect(shifts).toEqual([...shifts].sort((a, b) => a - b));
  });

  // The NA's front width was set from this car, so adjusted camber must not be added on top.
  it("keeps the lowered 1991 on -3.1 degrees where it was calibrated", () => {
    const loweredFt = STOCK_RIDE_HEIGHT + inchesToFeet(2.4);
    expect(Math.abs(shiftMm(WHEEL_POSITION.FRONT_LEFT, atCamber(-3.1, loweredFt), "na"))).toBeLessThan(0.5);
  });

  describe("with camber set at the upper arms", () => {
    const upperSet = (camberDeg: number, upperDeg: number): Settings => ({
      ...atCamber(camberDeg),
      frontUpperCamberDeg: upperDeg,
      rearUpperCamberDeg: upperDeg,
    });

    it("brings the wheel in, by the same amount on both sides", () => {
      // 86 mm of upright below the hub, over the 3 degrees past stock.
      expect(shiftMm(WHEEL_POSITION.FRONT_LEFT, upperSet(-3.5, -3), "na")).toBeCloseTo(-4.5, 1);
      expect(shiftMm(WHEEL_POSITION.FRONT_RIGHT, upperSet(-3.5, -3), "na")).toBeCloseTo(-4.5, 1);
    });

    it("adds to what the lower arms were set to first", () => {
      const lowerOnly = shiftMm(WHEEL_POSITION.FRONT_LEFT, atCamber(-1.5), "na");
      const both = shiftMm(WHEEL_POSITION.FRONT_LEFT, upperSet(-4.5, -3), "na");
      expect(lowerOnly).toBeGreaterThan(0);
      expect(both - lowerOnly).toBeCloseTo(-4.5, 1);
    });

    it("does nothing on cars with no upper arms to set", () => {
      const corner = WHEEL_POSITION.FRONT_LEFT;
      expect(shiftMm(corner, upperSet(-5, -3), "nd")).toBeCloseTo(shiftMm(corner, atCamber(-5), "nd"), 6);
    });
  });

  it("starts a bounce from the resting pose", () => {
    const settings = atCamber(-5);
    for (const axle of AXLES) {
      const corner = axle === "front" ? WHEEL_POSITION.FRONT_RIGHT : WHEEL_POSITION.REAR_LEFT;
      const { rotation } = calculateWheelPosition(corner, settings, "na");
      const bouncing = bounceCornerRotation(corner, settings, "na", 0);
      expect(bouncing.xRad).toBeCloseTo(rotation.x, 10);
      expect(bouncing.zRad).toBeCloseTo(rotation.z, 10);
    }
  });
});
