import type { AXLES, CAR_MODELS, SIDES, WHEEL_POSITION } from "@/constants/wheelPositions";

export type WheelPosition = (typeof WHEEL_POSITION)[keyof typeof WHEEL_POSITION];

export type Axle = (typeof AXLES)[number];

export type Side = (typeof SIDES)[number];

export type CarModel = (typeof CAR_MODELS)[number];

export interface WheelRotation {
  xRad: number;
  zRad: number;
}
