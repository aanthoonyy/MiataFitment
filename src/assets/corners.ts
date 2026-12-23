import { makeWheels } from "./wheels";
import { makeTires } from "./tire";
import { calculateWheelPosition } from "./common/wheelPositionCalculator";
import { CORNERS } from "@/constants/wheelPositions";

import type { Settings } from "@/types/settings";
import type { CarModel } from "@/types/car";
import type { WheelDesign } from "@/types/wheels";
import type { SuspensionArms } from "@/types/suspension";
import type { Corners } from "@/types/scene";

// A corner is a wheel and the tire around it, built, placed and torn down
// together. Everything here works on all four at once, because nothing in the
// scene ever wants just one.

// The settings that change the shape of a wheel or tire. Everything else only
// moves the corners, which placeCorners does without rebuilding them.
const SHAPE_KEYS: readonly (keyof Settings)[] = [
  "frontWheelWidthIn",
  "rearWheelWidthIn",
  "frontWheelDiameterIn",
  "rearWheelDiameterIn",
  "frontWheelOffsetMm",
  "rearWheelOffsetMm",
  "frontTireWidthMm",
  "rearTireWidthMm",
  "frontTireAspectRatio",
  "rearTireAspectRatio",
];

export const sameCornerShapes = (a: Settings, b: Settings) => SHAPE_KEYS.every((key) => a[key] === b[key]);

export function buildCorners(settings: Settings, model: CarModel, design: WheelDesign): Corners {
  const wheelBuilds = CORNERS.map((corner) => makeWheels(corner, settings, model, design));
  return {
    wheels: wheelBuilds.map(({ wheel }) => wheel),
    tires: CORNERS.map((corner) => makeTires(corner, settings, model)),
    pendingWheels: wheelBuilds.flatMap(({ wheel, fitted, hideFallback }) =>
      fitted && hideFallback ? [{ wheel, fitted, hideFallback }] : [],
    ),
  };
}

// Puts every corner back where the settings say it belongs, undoing whatever
// the bounce left behind.
export function placeCorners(corners: Corners, settings: Settings, model: CarModel, arms: SuspensionArms): void {
  CORNERS.forEach((corner, index) => {
    const { rotation, position } = calculateWheelPosition(corner, settings, model, arms);
    for (const object of [corners.wheels[index], corners.tires[index]]) {
      if (!object) continue;
      object.rotation.set(rotation.x, 0, rotation.z);
      object.position.set(position.x, position.y, position.z);
    }
  });
}
