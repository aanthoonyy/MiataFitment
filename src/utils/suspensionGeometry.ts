// Real Miata suspension geometry.
//
// Single source for these constants and formulas. They were previously
// duplicated across bounceSimulation.ts, SuspensionSettings.tsx and
// FitmentSettings.tsx, with a comment in one file pointing at another.

import { stockHubToFender } from "@/constants/chassisSpecs";
import { degreesToRadians, feetToInches, mmToFeet } from "@/utils/unitConversions";
import type { Axle, CarModel } from "@/types/car";
import type { ArmSpec, AxleStance } from "@/types/suspension";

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

export function camberFromHubToFender(axle: Axle, hubToFenderIn: number): number {
  const [square, linear, constant] = CAMBER_CURVE[axle];
  return square * hubToFenderIn * hubToFenderIn + linear * hubToFenderIn + constant;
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

// --- Where the hub goes when camber is set apart from the ride height ---
//
// Every Miata sets camber with eccentric bolts at the inner end of a lower arm or link, front
// and rear (Mazda's ND manual, and owners of the NA and NB). The top of the upright stays where
// it was and the bottom swings out around it, so the hub, part way down, moves outboard too.
// Adjustable upper arms do the opposite: the bottom stays, the top is pulled in, and the hub
// comes inboard with it.

// Height of that upper pivot above the hub.
// NA and NB front: a builder's measured upright, 123.5 mm; a second set of figures says 121.
// NA and NB rear: measured with the wheel upright, 16 3/16 in off the ground against a hub at
// 11 7/16, so 121 mm; a second set says 130. The NB is assumed to match the NA.
// ND, and the NC it shares its layout with: estimated. A kit builder's NC front model uses 133 mm,
// and nobody seems to have published the rear, so it is taken to be much the same.
const NA_UPPER_PIVOT_MM: Record<Axle, number> = { front: 123, rear: 121 };
const ND_UPPER_PIVOT_MM: Record<Axle, number> = { front: 133, rear: 130 };
const UPPER_PIVOT_ABOVE_HUB_MM: Record<CarModel, Record<Axle, number>> = {
  na: NA_UPPER_PIVOT_MM,
  nb: NA_UPPER_PIVOT_MM,
  nb2: NA_UPPER_PIVOT_MM,
  nc: ND_UPPER_PIVOT_MM,
  nd: ND_UPPER_PIVOT_MM,
};

// Height of the lower ball joint below the hub, from the only published set of NA measurements.
// Only the NA has upper arms to pick, so the others never use it.
const NA_LOWER_PIVOT_BELOW_HUB_MM: Record<Axle, number> = { front: 86, rear: 95 };

/**
 * How far outboard the hub sits for having its camber adjusted away from what the ride height
 * gives, plus anything the arms add by themselves. Zero on stock arms nobody adjusted, at any height.
 *
 * Lowering swings both arms, which moves the hub sideways as well, but only by millimetres, and
 * the arm angles anyone has published disagree on how many. So it is left out. The hub also
 * rises a little as it swings, but ride height is set as the hub's own height, so that is
 * already in it.
 */
export function armShiftOutboardFt(
  { model, axle, rideHeightFt }: AxleStance,
  camberDeg: number,
  { movesEnd, hubOutboardMm }: ArmSpec,
): number {
  const settledRad = degreesToRadians(camberFromRideHeight(model, axle, rideHeightFt));
  const swing = Math.sin(settledRad) - Math.sin(degreesToRadians(camberDeg));
  const pivotAboveHubMm =
    movesEnd === "lower" ? UPPER_PIVOT_ABOVE_HUB_MM[model][axle] : -NA_LOWER_PIVOT_BELOW_HUB_MM[axle];
  return mmToFeet(pivotAboveHubMm * swing + hubOutboardMm);
}

/** The most negative camber a set of arms can be adjusted to. Lower cars start from more. */
export function mostNegativeCamber({ model, axle, rideHeightFt }: AxleStance, { addedCamberDeg }: ArmSpec): number {
  return clampCamber(camberFromRideHeight(model, axle, rideHeightFt) - addedCamberDeg);
}

/** Half a step of slack, so a slider resting on the limit isn't past it. */
export const isCamberPastReach = (camberDeg: number, reachDeg: number): boolean =>
  camberDeg < reachDeg - CAMBER_RANGE.step / 2;
