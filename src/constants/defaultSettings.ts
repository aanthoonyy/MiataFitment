import { STOCK_CAMBER_DEG, STOCK_CASTER_DEG, STOCK_RIDE_HEIGHT } from "@/utils/suspensionGeometry";
import { DEFAULT_SPRING_RATE_LB_IN } from "@/utils/bounceSimulation";
import type { Settings } from "@/types/settings";

export const DEFAULT_SETTINGS: Settings = {
  frontCamberDeg: STOCK_CAMBER_DEG,
  rearCamberDeg: STOCK_CAMBER_DEG,
  frontUpperCamberDeg: 0,
  rearUpperCamberDeg: 0,
  frontCasterDeg: STOCK_CASTER_DEG,
  frontToeRad: 0,
  rearToeRad: 0,

  // SuspensionSettings compares ride height against STOCK_RIDE_HEIGHT with
  // === to show the "Stock (…)" label, so these must stay exactly equal.
  rideHeightFrontFt: STOCK_RIDE_HEIGHT,
  rideHeightRearFt: STOCK_RIDE_HEIGHT,

  springRateLbIn: DEFAULT_SPRING_RATE_LB_IN,

  frontTireWidthMm: 185,
  frontTireAspectRatio: 60,

  frontWheelWidthIn: 6,
  frontWheelDiameterIn: 14,
  frontWheelOffsetMm: 45,
  frontWheelSpacerMm: 0,

  rearTireWidthMm: 185,
  rearTireAspectRatio: 60,

  rearWheelWidthIn: 6,
  rearWheelDiameterIn: 14,
  rearWheelOffsetMm: 45,
  rearWheelSpacerMm: 0,
};
