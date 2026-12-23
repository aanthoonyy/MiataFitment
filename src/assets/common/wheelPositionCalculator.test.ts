import { describe, expect, it } from "vitest";

import { DEFAULT_SETTINGS } from "@/constants/defaultSettings";
import { AXLES, CAR_MODELS, CORNERS, WHEEL_POSITION, cornerAnchor, isLeft } from "@/constants/wheelPositions";
import type { CarModel, WheelPosition } from "@/types/car";
import { STOCK_ARMS } from "@/constants/suspensionArms";
import type { Settings } from "@/types/settings";
import type { SuspensionArms } from "@/types/suspension";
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

  describe("with different arms on an NA", () => {
    const movedMm = (
      arms: Partial<SuspensionArms>,
      corner: WheelPosition,
      camberDeg: number,
      model: CarModel = "na",
    ) => {
      const settings = atCamber(camberDeg);
      const side = isLeft(corner) ? 1 : -1;
      const zFt = (fitted: SuspensionArms) => side * calculateWheelPosition(corner, settings, model, fitted).position.z;
      return inchesToMm(feetToInches(zFt({ ...STOCK_ARMS, ...arms }) - zFt(STOCK_ARMS)));
    };

    it("brings the wheel in where stock arms push it out", () => {
      // 86 mm below the hub coming in, against 123 mm above it going out, over 3 degrees.
      expect(movedMm({ front: "upperArms" }, WHEEL_POSITION.FRONT_LEFT, -3.5)).toBeCloseTo(-10.9, 1);
      expect(movedMm({ front: "upperArms" }, WHEEL_POSITION.FRONT_RIGHT, -3.5)).toBeCloseTo(-10.9, 1);
    });

    it("moves nothing until camber is set", () => {
      expect(movedMm({ front: "upperArms" }, WHEEL_POSITION.FRONT_LEFT, -0.5)).toBeCloseTo(0, 6);
    });

    it("moves the wheel the stock way on longer ball joints", () => {
      expect(movedMm({ front: "longBallJoints" }, WHEEL_POSITION.FRONT_LEFT, -4)).toBeCloseTo(0, 6);
    });

    it("widens only the rear on NB uprights", () => {
      expect(movedMm({ rear: "nbUprights" }, WHEEL_POSITION.REAR_RIGHT, -0.5)).toBeCloseTo(5, 6);
      expect(movedMm({ rear: "nbUprights" }, WHEEL_POSITION.FRONT_RIGHT, -0.5)).toBeCloseTo(0, 6);
    });

    it("leaves the other cars on their own arms", () => {
      expect(movedMm({ front: "upperArms" }, WHEEL_POSITION.FRONT_LEFT, -5, "nd")).toBeCloseTo(0, 6);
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
