import type { Axle } from "@/constants/wheelPositions";
import type { Settings } from "@/types/settings";

interface AlignmentKeys {
  rideHeightFt: keyof Settings;
  camberDeg: keyof Settings;
  toeRad: keyof Settings;
}

// Which setting holds each alignment value for a given axle. Caster is absent
// because it is a front-only adjustment with no rear twin.
export const ALIGNMENT_KEYS: Record<Axle, AlignmentKeys> = {
  front: {
    rideHeightFt: "rideHeightFrontFt",
    camberDeg: "frontCamberDeg",
    toeRad: "frontToeRad",
  },
  rear: {
    rideHeightFt: "rideHeightRearFt",
    camberDeg: "rearCamberDeg",
    toeRad: "rearToeRad",
  },
};
