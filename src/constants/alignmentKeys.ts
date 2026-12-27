import type { Axle } from "@/types/car";
import type { AlignmentKeys } from "@/types/settings";

// Which setting holds each alignment value for a given axle. Caster is absent
// because it is a front-only adjustment with no rear twin.
export const ALIGNMENT_KEYS: Record<Axle, AlignmentKeys> = {
  front: {
    rideHeightFt: "rideHeightFrontFt",
    camberDeg: "frontCamberDeg",
    upperCamberDeg: "frontUpperCamberDeg",
    toeRad: "frontToeRad",
  },
  rear: {
    rideHeightFt: "rideHeightRearFt",
    camberDeg: "rearCamberDeg",
    upperCamberDeg: "rearUpperCamberDeg",
    toeRad: "rearToeRad",
  },
};
