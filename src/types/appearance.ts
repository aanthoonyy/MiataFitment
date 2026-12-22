import type { WHEEL_PARTS, WHEEL_SURFACES } from "@/constants/wheelFinish";
import type { BodyParts } from "@/types/bodyParts";

// The paint settings resolved into the one shape the renderer takes, so the
// body never picks the store apart itself.
export interface CarPaint {
  hex: string;
  metallic: boolean;
}

export type WheelPartRole = (typeof WHEEL_PARTS)[number];

export type WheelSurface = (typeof WHEEL_SURFACES)[number];

export interface WheelPartFinish {
  hex: string;
  surface: WheelSurface;
}

export type WheelFinish = Record<WheelPartRole, WheelPartFinish>;

export interface CarAppearance {
  parts: BodyParts;
  paint: CarPaint;
  wheels: WheelFinish;
}
