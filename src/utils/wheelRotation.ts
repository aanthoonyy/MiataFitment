import { isLeft as isLeftCorner, type WheelPosition } from "@/constants/wheelPositions";
import { degreesToRadians } from "./unitConversions";

export interface WheelRotation {
  xRad: number;
  zRad: number;
}

// A wheel is modelled lying on its side, so a quarter turn stands it up.
const UPRIGHT_RAD = Math.PI / 2;

/** How a corner's wheel is turned in the scene, mirrored so both sides lean and toe alike. */
export function wheelRotation(corner: WheelPosition, camberDeg: number, toeRad: number): WheelRotation {
  const mirror = isLeftCorner(corner) ? 1 : -1;
  return {
    xRad: UPRIGHT_RAD + mirror * degreesToRadians(camberDeg),
    zRad: mirror * toeRad,
  };
}
