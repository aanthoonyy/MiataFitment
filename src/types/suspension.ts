import type { Axle, CarModel } from "@/types/car";

/** An axle's camber, and how much of it the upper arms are responsible for. */
export interface CamberSplit {
  camberDeg: number;
  upperCamberDeg: number;
}

export interface AxleStance {
  model: CarModel;
  axle: Axle;
  rideHeightFt: number;
}
