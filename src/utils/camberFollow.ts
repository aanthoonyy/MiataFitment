import { ALIGNMENT_KEYS } from "@/constants/alignmentKeys";
import { AXLES, type Axle, type CarModel } from "@/constants/wheelPositions";
import type { Settings } from "@/types/settings";
import { CAMBER_RANGE, camberFromRideHeight } from "./suspensionGeometry";

interface Stance {
  model: CarModel;
  settings: Settings;
}

const unadjustedCamber = ({ model, settings }: Stance, axle: Axle): number =>
  camberFromRideHeight(model, axle, settings[ALIGNMENT_KEYS[axle].rideHeightFt]);

// Camber somebody dialled in, or saved, no longer matches the suspension's own, so it is
// left alone without having to remember who set it.
function isUnadjusted(stance: Stance, axle: Axle): boolean {
  const camberDeg = stance.settings[ALIGNMENT_KEYS[axle].camberDeg];
  return Math.abs(camberDeg - unadjustedCamber(stance, axle)) < CAMBER_RANGE.step / 2;
}

/** Settings after a change, with each axle's camber carried along if it was never adjusted. */
export function followRideHeight(before: Stance, after: Stance): Settings {
  const settings = { ...after.settings };
  for (const axle of AXLES) {
    const key = ALIGNMENT_KEYS[axle].camberDeg;
    const camberUntouched = before.settings[key] === after.settings[key];
    if (camberUntouched && isUnadjusted(before, axle)) settings[key] = unadjustedCamber(after, axle);
  }
  return settings;
}
