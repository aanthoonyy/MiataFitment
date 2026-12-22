import type { Settings } from "@/types/settings";

export interface SettingRange {
  min: number;
  max: number;
  step: number;
}

// The sizes that exist, or nearly do, for a Miata. Wide enough for the silliest
// real builds, tight enough that nothing in range breaks the drawing.
export const WHEEL_WIDTH_RANGE_IN: SettingRange = { min: 4, max: 13, step: 0.5 };
export const WHEEL_DIAMETER_RANGE_IN: SettingRange = { min: 12, max: 20, step: 1 };
export const WHEEL_OFFSET_RANGE_MM: SettingRange = { min: -60, max: 80, step: 1 };
export const WHEEL_SPACER_RANGE_MM: SettingRange = { min: 0, max: 50, step: 1 };
export const TIRE_WIDTH_RANGE_MM: SettingRange = { min: 125, max: 315, step: 10 };
export const TIRE_ASPECT_RANGE_PERCENT: SettingRange = { min: 20, max: 80, step: 5 };

export const SETTING_RANGES: Partial<Record<keyof Settings, SettingRange>> = {
  frontWheelWidthIn: WHEEL_WIDTH_RANGE_IN,
  rearWheelWidthIn: WHEEL_WIDTH_RANGE_IN,
  frontWheelDiameterIn: WHEEL_DIAMETER_RANGE_IN,
  rearWheelDiameterIn: WHEEL_DIAMETER_RANGE_IN,
  frontWheelOffsetMm: WHEEL_OFFSET_RANGE_MM,
  rearWheelOffsetMm: WHEEL_OFFSET_RANGE_MM,
  frontWheelSpacerMm: WHEEL_SPACER_RANGE_MM,
  rearWheelSpacerMm: WHEEL_SPACER_RANGE_MM,
  frontTireWidthMm: TIRE_WIDTH_RANGE_MM,
  rearTireWidthMm: TIRE_WIDTH_RANGE_MM,
  frontTireAspectRatio: TIRE_ASPECT_RANGE_PERCENT,
  rearTireAspectRatio: TIRE_ASPECT_RANGE_PERCENT,
};

export function clampToRange(value: number, { min, max }: SettingRange): number {
  return Math.min(Math.max(value, min), max);
}
