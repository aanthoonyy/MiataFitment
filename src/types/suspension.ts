import type { ARM_CHOICES } from "@/constants/suspensionArms";
import type { Axle, CarModel } from "@/types/car";

export type ArmChoice = (typeof ARM_CHOICES)[number];

export type SuspensionArms = Readonly<Record<Axle, ArmChoice>>;

/** The end of the upright that moves when camber is set. The other end is what it turns about. */
export type CamberEnd = "upper" | "lower";

export interface AxleStance {
  model: CarModel;
  axle: Axle;
  rideHeightFt: number;
}

export interface ArmSpec {
  choice: ArmChoice;
  movesEnd: CamberEnd;
  /** Negative camber it can add to what the ride height gives. */
  addedCamberDeg: number;
  /** How far it moves the hub outboard before any camber is set. */
  hubOutboardMm: number;
}
