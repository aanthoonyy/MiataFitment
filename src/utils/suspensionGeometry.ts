// Real Miata suspension geometry.
//
// Single source for these constants and formulas. They were previously
// duplicated across bounceSimulation.ts, SuspensionSettings.tsx and
// FitmentSettings.tsx, with a comment in one file pointing at another.

import type { Axle, CarModel } from "@/constants/wheelPositions";
import { stockHubToFender } from "@/constants/chassisSpecs";
import { feetToInches, mmToFeet } from "@/utils/unitConversions";

/** Ride-height slider value corresponding to a stock car: hub height in scene feet. */
export const STOCK_RIDE_HEIGHT = -2.65;

/**
 * Adjustable ranges for the alignment controls.
 *
 * These are shared deliberately: CAMBER_RANGE is both the slider's bounds and
 * the clamp applied in wheelPositionCalculator. They were previously two
 * independent copies, so a change to one would have let the UI offer a value
 * the renderer silently clamped away.
 */
export const RIDE_HEIGHT_RANGE = { min: -3, max: -2, step: 0.01 } as const;
export const CAMBER_RANGE = { min: -20, max: 1, step: 0.1 } as const;
export const CASTER_RANGE = { min: 3, max: 8, step: 0.1 } as const;
// Per wheel, positive is toe-in. Stored in radians, so a step is about 0.06 degrees.
export const TOE_RANGE = { min: -0.05, max: 0.05, step: 0.001 } as const;

/** Clamp a camberDeg value to the range the renderer will actually honour. */
export function clampCamber(camberDeg: number): number {
  return Math.min(Math.max(camberDeg, CAMBER_RANGE.min), CAMBER_RANGE.max);
}

/** Camber on a stock car, before any lowering adds to it. */
export const STOCK_CAMBER_DEG = -0.5;
/** Caster the factory track and wheelbase figures are taken at. */
export const STOCK_CASTER_DEG = 5;
// Caster swings the lower ball joint forward, carrying the hub with it.
const CASTER_SHIFT_MM_PER_DEG = 2.1;

/** How far more-than-stock caster moves the front hubs towards the nose. */
export function casterShiftForwardFt(casterDeg: number): number {
  return mmToFeet((casterDeg - STOCK_CASTER_DEG) * CASTER_SHIFT_MM_PER_DEG);
}

/** Hub-to-fender distance (inches) with the car sitting at rest. */
export function hubToFenderAtRest(model: CarModel, axle: Axle, rideHeightFt: number): number {
  return stockHubToFender(model, axle) - feetToInches(rideHeightFt - STOCK_RIDE_HEIGHT);
}

// --- Camber as a function of hub-to-fender, fitted from real geometry ---

// Quadratic, linear and constant terms of the fit for each axle.
const CAMBER_CURVE: Record<Axle, readonly [number, number, number]> = {
  front: [-0.09632, 3.37758, -29.64574],
  rear: [-0.07764, 2.73651, -24.17385],
};

export function camberFromHubToFender(
  axle: Axle,
  hubToFenderIn: number,
): number {
  const [square, linear, constant] = CAMBER_CURVE[axle];
  return (
    square * hubToFenderIn * hubToFenderIn + linear * hubToFenderIn + constant
  );
}

// The fits keep steepening past any height a real car reaches. Lowered NAs with alignment
// sheets sit at 3 to 4.3 degrees around 10.5 in, so camber stops building below this.
const LOWEST_CAMBER_FIT_IN = 9;

/** Camber the suspension settles at for a ride height, if nobody adjusts it. */
export function camberFromRideHeight(model: CarModel, axle: Axle, rideHeightFt: number): number {
  const hubToFenderIn = Math.max(hubToFenderAtRest(model, axle, rideHeightFt), LOWEST_CAMBER_FIT_IN);
  const gainedDeg =
    camberFromHubToFender(axle, hubToFenderIn) - camberFromHubToFender(axle, stockHubToFender(model, axle));
  return clampCamber(Number((STOCK_CAMBER_DEG + gainedDeg).toFixed(1)));
}
