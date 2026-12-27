import { ALIGNMENT_KEYS } from "@/constants/alignmentKeys";
import { clampToRange } from "@/constants/settingRanges";
import { offersUpperArms } from "@/constants/suspensionArms";
import type { Axle } from "@/types/car";
import type { Settings, Stance } from "@/types/settings";
import { CAMBER_RANGE, UPPER_CAMBER_RANGE } from "./suspensionGeometry";

// Sliders and sums both leave specks like -3.3000000000000003 behind.
const toTenth = (deg: number): number => Number(deg.toFixed(1));

export const upperCamberDeg = ({ model, settings }: Stance, axle: Axle): number =>
  offersUpperArms(model) ? settings[ALIGNMENT_KEYS[axle].upperCamberDeg] : 0;

/** What the ride height and the lower arms give before the upper arms add theirs. */
export const lowerCamberDeg = (stance: Stance, axle: Axle): number =>
  toTenth(stance.settings[ALIGNMENT_KEYS[axle].camberDeg] - upperCamberDeg(stance, axle));

/** Sets the lower arms and leaves the upper ones, short of more camber than can be drawn. */
export function withLowerCamber(stance: Stance, axle: Axle, lowerDeg: number): Partial<Settings> {
  const camberDeg = clampToRange(lowerDeg + upperCamberDeg(stance, axle), CAMBER_RANGE);
  return { [ALIGNMENT_KEYS[axle].camberDeg]: toTenth(camberDeg) };
}

/** Sets the upper arms and leaves the lower ones, short of more camber than can be drawn. */
export function withUpperCamber(stance: Stance, axle: Axle, upperDeg: number): Partial<Settings> {
  const lowerDeg = lowerCamberDeg(stance, axle);
  const camberDeg = clampToRange(lowerDeg + clampToRange(upperDeg, UPPER_CAMBER_RANGE), CAMBER_RANGE);
  const keys = ALIGNMENT_KEYS[axle];
  return { [keys.camberDeg]: toTenth(camberDeg), [keys.upperCamberDeg]: toTenth(camberDeg - lowerDeg) };
}

/** Sets the camber at the lower arms. The upper ones only give some back once the lower run out. */
export function withCamber(stance: Stance, axle: Axle, camberDeg: number): Partial<Settings> {
  const keys = ALIGNMENT_KEYS[axle];
  if (!offersUpperArms(stance.model)) return { [keys.camberDeg]: toTenth(camberDeg) };
  const lowerDeg = Math.min(camberDeg - upperCamberDeg(stance, axle), CAMBER_RANGE.max);
  return { [keys.camberDeg]: toTenth(camberDeg), [keys.upperCamberDeg]: toTenth(camberDeg - lowerDeg) };
}
