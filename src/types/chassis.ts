import type { Axle } from "@/types/car";

/** A wheel owners report sitting level with the stock fenders. */
export interface FlushWheel {
  widthIn: number;
  offsetMm: number;
}

export interface ChassisSpecs {
  wheelbaseMm: number;
  trackMm: Record<Axle, number>;
  /** Offset of the wheel the track was quoted with; track alone doesn't locate the hub. */
  trackWheelOffsetMm: number;
  flushWheel: FlushWheel;
}

// Measured off the .glb in its own inches: distance along z towards the nose, height along y.
export interface ShellMeasurements {
  archCentreIn: Record<Axle, number>;
  archLipHeightIn: Record<Axle, number>;
  archLipFromCentreIn: Record<Axle, number>;
  /** How much wider the front lips sit than they should once the rear ones are right. */
  frontLipExcessMm: number;
  /** Real inches the rear arch is modelled too low by, relative to the front one. */
  rearLipShortfallIn: number;
}

export interface ShellFit {
  /** Scene feet per shell inch: across the car, then for both its height and length. */
  widthScale: number;
  lengthScale: number;
  xFt: number;
  yFt: number;
  /** Nose-down tilt that lifts the rear arch to its real height. */
  noseDownRad: number;
}
