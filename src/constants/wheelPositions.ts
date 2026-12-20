import type { WheelAnchor } from "@/types/wheels";
import { axlePositionFt, drawnHubFaceFt } from "@/constants/chassisSpecs";

export const WheelPosition = {
  FRONT_LEFT: "FL",
  FRONT_RIGHT: "FR",
  REAR_LEFT: "BL",
  REAR_RIGHT: "BR",
} as const;

export type WheelPosition = (typeof WheelPosition)[keyof typeof WheelPosition];

export const AXLES = ["front", "rear"] as const;
export type Axle = (typeof AXLES)[number];

export const SIDES = ["left", "right"] as const;
export type Side = (typeof SIDES)[number];

// Every corner, in the order the scene builds them. Wheels and tires are held
// in parallel arrays indexed by it, so it has to stay fixed.
export const CORNERS = [
  WheelPosition.FRONT_LEFT,
  WheelPosition.REAR_LEFT,
  WheelPosition.REAR_RIGHT,
  WheelPosition.FRONT_RIGHT,
] as const;

// Which axle and side each corner is on. A lookup rather than a read of the
// letters in the code, so adding a corner is a compile error here instead of a
// silent miss in whichever files happened to parse the string.
const CORNER_LAYOUT: Record<WheelPosition, { axle: Axle; side: Side }> = {
  FL: { axle: "front", side: "left" },
  FR: { axle: "front", side: "right" },
  BL: { axle: "rear", side: "left" },
  BR: { axle: "rear", side: "right" },
};

export const axleOf = (corner: WheelPosition): Axle =>
  CORNER_LAYOUT[corner].axle;

export const sideOf = (corner: WheelPosition): Side =>
  CORNER_LAYOUT[corner].side;

export const isFront = (corner: WheelPosition): boolean =>
  axleOf(corner) === "front";

export const isRear = (corner: WheelPosition): boolean =>
  axleOf(corner) === "rear";

export const isLeft = (corner: WheelPosition): boolean =>
  sideOf(corner) === "left";

export const CAR_MODELS = ["na", "nb", "nc", "nd"] as const;

export type CarModel = (typeof CAR_MODELS)[number];

export function isCarModel(value: unknown): value is CarModel {
  return (
    typeof value === "string" &&
    (CAR_MODELS as readonly string[]).includes(value)
  );
}

// All measurements are in feet (1 unit = 1 foot in Three.js)
// X: Positive values move wheels towards rear of car, negative towards front
// Z: Positive values move wheels towards left side, negative towards right
// Y (ride height): Controlled by settings.rideHeightFrontFt/Rear

/** Where a corner's hub face sits on the car before any of the user's settings apply. */
export function cornerAnchor(model: CarModel, corner: WheelPosition): WheelAnchor {
  const axle = axleOf(corner);
  const hubFaceFt = drawnHubFaceFt(model, axle);
  return {
    x: axlePositionFt(model, axle),
    z: isLeft(corner) ? hubFaceFt : -hubFaceFt,
  };
}
