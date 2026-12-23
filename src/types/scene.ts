import type * as THREE from "three";
import type { PartShot } from "@/types/partShots";
import type { Rake } from "@/types/rake";
import type { CarModel } from "@/types/car";
import type { WheelDesign } from "@/types/wheels";
import type { Settings } from "@/types/settings";
import type { CarAppearance } from "@/types/appearance";
import type { SuspensionArms } from "@/types/suspension";

export interface Bubbles {
  step(elapsedSeconds: number): void;
  /** Point sizes are in pixels, so they need the canvas height and lens. */
  resize(drawingBufferHeight: number, camera: THREE.PerspectiveCamera): void;
  setVisible(visible: boolean): void;
  dispose(): void;
}

export interface Pose {
  position: THREE.Vector3;
  target: THREE.Vector3;
}

export interface Flight {
  from: Pose;
  to: Pose;
  startedAt: number;
}

export interface CameraFlight {
  /**
   * Glide to a part, remembering where the user was looking the first time.
   * `anchor`, when known, is the part's real centre and overrides the shot's estimate.
   */
  focus(shot: PartShot, car: THREE.Object3D, anchor?: THREE.Vector3 | null): void;
  /** Glide back to the remembered view, unless the user has since moved the camera. */
  release(): void;
  /** Advance any glide in progress; call once per frame. */
  step(): void;
  /** True while a glide owns the camera. */
  isFlying(): boolean;
  dispose(): void;
}

export interface Corners {
  wheels: THREE.Object3D[];
  tires: THREE.Object3D[];
  pendingWheels: {
    wheel: THREE.Object3D;
    fitted: Promise<THREE.Object3D>;
    hideFallback: () => void;
  }[];
}

export interface Ground {
  /** Pitches the car until its tires rest on the grid; reports the rake that took. */
  standOn(car: THREE.Object3D, tires: THREE.Object3D[]): Rake;
  /** Hides only the grid; the car still pitches onto where it would be. */
  setVisible(visible: boolean): void;
  dispose(): void;
}

export interface FitmentSnapshot {
  model: CarModel;
  wheelDesign: WheelDesign;
  settings: Settings;
  arms: SuspensionArms;
  appearance: CarAppearance;
}

export interface SceneAssetError {
  kind: "car" | "wheel";
  cause: unknown;
}

export interface SceneFitment {
  replaceFitment(next: FitmentSnapshot): void;
  showBounce(bodyDropIn: number | null): void;
  showGround(visible: boolean): void;
  /** Centre of the front wheel on the camera's starting side, once corners exist. */
  frontWheelCentre(): THREE.Vector3 | null;
  dispose(): void;
}

export type LoadedPart = { path: string; object: THREE.Object3D };
