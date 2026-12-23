import type { Axle, CarModel } from "@/types/car";
import type { ArmSpec, SuspensionArms } from "@/types/suspension";

export const ARM_CHOICES = ["stock", "longBallJoints", "upperArms", "nbUprights"] as const;

export const STOCK_ARMS: SuspensionArms = { front: "stock", rear: "stock" };

// What the factory eccentric bolts have left. Mazda's limit isn't published anywhere we found, so
// this is an estimate from what owners get on stock arms.
const STOCK_BOLTS_DEG = 1;
// The rest are sellers' claims, on top of the bolts.
const LONG_BALL_JOINTS_DEG = 3;
const FRONT_UPPER_ARMS_DEG = 3;
const REAR_UPPER_ARMS_DEG = 8;
const NB_UPRIGHTS_OUTBOARD_MM = 5;

const STOCK_SPEC: ArmSpec = {
  choice: "stock",
  movesEnd: "lower",
  addedCamberDeg: STOCK_BOLTS_DEG,
  hubOutboardMm: 0,
};

/** What fits the NA, stock first. */
export const ARM_SPECS: Record<Axle, readonly ArmSpec[]> = {
  front: [
    STOCK_SPEC,
    { ...STOCK_SPEC, choice: "longBallJoints", addedCamberDeg: STOCK_BOLTS_DEG + LONG_BALL_JOINTS_DEG },
    { ...STOCK_SPEC, choice: "upperArms", movesEnd: "upper", addedCamberDeg: STOCK_BOLTS_DEG + FRONT_UPPER_ARMS_DEG },
  ],
  rear: [
    STOCK_SPEC,
    { ...STOCK_SPEC, choice: "upperArms", movesEnd: "upper", addedCamberDeg: STOCK_BOLTS_DEG + REAR_UPPER_ARMS_DEG },
    { ...STOCK_SPEC, choice: "nbUprights", hubOutboardMm: NB_UPRIGHTS_OUTBOARD_MM },
  ],
};

export const offersArms = (model: CarModel): boolean => model === "na";

/** The arms a car is drawn with. Ones left over from an NA do nothing on the other cars. */
export function armSpec(model: CarModel, axle: Axle, arms: SuspensionArms): ArmSpec {
  if (!offersArms(model)) return STOCK_SPEC;
  return ARM_SPECS[axle].find(({ choice }) => choice === arms[axle]) ?? STOCK_SPEC;
}
