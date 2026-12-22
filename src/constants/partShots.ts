import type { BodySlot } from "@/constants/bodyParts";

/** Anything in the customisation card the camera can close in on. */
export type FocusTarget = BodySlot | "wheels";

/**
 * Where the camera goes to look at one part.
 *
 * `focus` is the point to look at, as a fraction of the car's half-extents from
 * its centre: x along the length (−1 nose, +1 tail), y up, z across (+1 is the
 * side the camera starts on). Angles follow the starting view: azimuth swings
 * from that side toward the nose (negative swings toward the tail), elevation
 * looks down.
 */
export interface PartShot {
  focus: readonly [number, number, number];
  azimuthDeg: number;
  elevationDeg: number;
  distanceFt: number;
}

export const PART_SHOTS: Record<FocusTarget, PartShot> = {
  bumperFront: { focus: [-0.9, -0.3, 0], azimuthDeg: 70, elevationDeg: 8, distanceFt: 13 },
  bumperRear: { focus: [0.9, -0.3, 0], azimuthDeg: -70, elevationDeg: 8, distanceFt: 13 },
  fendersFront: { focus: [-0.55, 0, 0.8], azimuthDeg: 35, elevationDeg: 10, distanceFt: 11 },
  flaresFront: { focus: [-0.55, -0.2, 0.9], azimuthDeg: 30, elevationDeg: 5, distanceFt: 10 },
  flaresRear: { focus: [0.55, -0.2, 0.9], azimuthDeg: -30, elevationDeg: 5, distanceFt: 10 },
  skirts: { focus: [0, -0.6, 0.9], azimuthDeg: 0, elevationDeg: 5, distanceFt: 16 },
  roof: { focus: [0.1, 0.6, 0], azimuthDeg: 20, elevationDeg: 30, distanceFt: 13 },
  wing: { focus: [0.85, 0.3, 0], azimuthDeg: -60, elevationDeg: 20, distanceFt: 11 },
  headlights: { focus: [-0.75, 0.1, 0.3], azimuthDeg: 55, elevationDeg: 12, distanceFt: 10 },
  rack: { focus: [0.75, 0.4, 0], azimuthDeg: -45, elevationDeg: 30, distanceFt: 11 },
  mirrors: { focus: [-0.03, 0.3, 1], azimuthDeg: 40, elevationDeg: 12, distanceFt: 7 },
  wheels: { focus: [-0.55, -0.4, 0.9], azimuthDeg: 25, elevationDeg: 4, distanceFt: 9 },
};
