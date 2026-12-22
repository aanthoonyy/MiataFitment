import type { FocusTarget, PartShot } from "@/types/partShots";

export const PART_SHOTS: Record<FocusTarget, PartShot> = {
  bumperFront: { focus: [-0.9, -0.3, 0], azimuthDeg: 70, elevationDeg: 8, distanceFt: 13 },
  bumperRear: { focus: [0.9, -0.3, 0], azimuthDeg: -70, elevationDeg: 8, distanceFt: 13 },
  fendersFront: { focus: [-0.55, 0, 0.8], azimuthDeg: 35, elevationDeg: 10, distanceFt: 11 },
  flaresFront: { focus: [-0.55, -0.2, 0.9], azimuthDeg: 30, elevationDeg: 5, distanceFt: 10 },
  flaresRear: { focus: [0.55, -0.2, 0.9], azimuthDeg: -30, elevationDeg: 5, distanceFt: 10 },
  skirts: { focus: [0, -0.6, 0.9], azimuthDeg: 0, elevationDeg: 5, distanceFt: 16 },
  roof: { focus: [0.1, 0.6, 0], azimuthDeg: 20, elevationDeg: 30, distanceFt: 13 },
  wing: { focus: [0.85, 0.3, 0], azimuthDeg: -60, elevationDeg: 20, distanceFt: 11 },
  headlights: { focus: [-0.75, 0.1, 0.3], azimuthDeg: 55, elevationDeg: 12, distanceFt: 10 },
  rack: { focus: [0.75, 0.4, 0], azimuthDeg: -45, elevationDeg: 30, distanceFt: 11 },
  mirrors: { focus: [-0.03, 0.3, 1], azimuthDeg: 40, elevationDeg: 12, distanceFt: 7 },
  wheels: { focus: [-0.55, -0.4, 0.9], azimuthDeg: 25, elevationDeg: 4, distanceFt: 9 },
};
