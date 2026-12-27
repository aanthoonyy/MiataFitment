import type { CarModel } from "@/types/car";
import type { SPRING_PRESETS } from "@/constants/springPresets";

// A type alias rather than an interface on purpose: it gets an implicit index
// signature, which is what lets a Settings object be written straight into the
// loosely typed payload that goes to the database.
export type Settings = {
  frontCamberDeg: number;
  rearCamberDeg: number;
  /** The part of the camber above that is set at the upper arms. The lower arms make up the rest. */
  frontUpperCamberDeg: number;
  rearUpperCamberDeg: number;
  frontCasterDeg: number;
  frontToeRad: number;
  rearToeRad: number;
  rideHeightFrontFt: number;
  rideHeightRearFt: number;
  springRateLbIn: number;
  frontTireWidthMm: number;
  frontTireAspectRatio: number;
  frontWheelWidthIn: number;
  frontWheelDiameterIn: number;
  frontWheelOffsetMm: number;
  frontWheelSpacerMm: number;
  rearTireWidthMm: number;
  rearTireAspectRatio: number;
  rearWheelWidthIn: number;
  rearWheelDiameterIn: number;
  rearWheelOffsetMm: number;
  rearWheelSpacerMm: number;
};

export interface AlignmentKeys {
  rideHeightFt: keyof Settings;
  camberDeg: keyof Settings;
  upperCamberDeg: keyof Settings;
  toeRad: keyof Settings;
}

export interface SettingRange {
  min: number;
  max: number;
  step: number;
}

export type UserSettings = {
  metric: boolean;
};

export type SettingPair = readonly [keyof Settings, keyof Settings];

export interface Stance {
  model: CarModel;
  settings: Settings;
}

/** What typed text means for the car: a size, maybe a size, or nothing yet. */
export type NumberEntry = { state: "finished" | "maybeUnfinished"; value: number } | { state: "unusable" };

export type SpringPreset = (typeof SPRING_PRESETS)[number];
