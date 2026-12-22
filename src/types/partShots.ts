import type { BodySlot } from "@/types/bodyParts";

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
