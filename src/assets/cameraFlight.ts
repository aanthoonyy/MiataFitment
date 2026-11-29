import * as THREE from "three";
import type { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

import type { PartShot } from "@/constants/partShots";
import { narrowScreenScale, orbitOffset } from "./cameraMaker";

const FLIGHT_SECONDS = 0.6;

interface Pose {
  position: THREE.Vector3;
  target: THREE.Vector3;
}

interface Flight {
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

export function createCameraFlight(camera: THREE.PerspectiveCamera, controls: OrbitControls): CameraFlight {
  let flight: Flight | null = null;
  let home: Pose | null = null;
  let carCentre: THREE.Vector3 | null = null;

  // A hand on the car wins: stop gliding and forget the way back. Shots pivot on
  // the part they look at, so hand the pivot back to the car's middle first.
  const onUserGrab = () => {
    if (home && carCentre) controls.target.copy(pivotNearestTo(carCentre, camera, controls));
    land();
    home = null;
  };
  controls.addEventListener("start", onUserGrab);

  // Damping off for the glide: it drops any leftover momentum from a flick,
  // which would otherwise tug against the flight.
  const flyTo = (to: Pose) => {
    flight = { from: currentPose(camera, controls), to, startedAt: performance.now() };
    controls.enableDamping = false;
  };
  const land = () => {
    flight = null;
    controls.enableDamping = true;
  };

  return {
    focus(shot, car, anchor) {
      home ??= currentPose(camera, controls);
      carCentre = new THREE.Box3().setFromObject(car).getCenter(new THREE.Vector3());
      flyTo(shotPose(shot, car, anchor ?? null, narrowScreenScale(camera.aspect)));
    },
    release() {
      if (!home) return;
      flyTo(home);
      home = null;
    },
    step() {
      if (!flight) return;
      const progress = Math.min((performance.now() - flight.startedAt) / 1000 / FLIGHT_SECONDS, 1);
      applyPose(camera, controls, blendPoses(flight.from, flight.to, easeInOut(progress)));
      if (progress === 1) land();
    },
    isFlying() {
      return flight !== null;
    },
    dispose() {
      controls.removeEventListener("start", onUserGrab);
    },
  };
}

/**
 * The point along the camera's line of sight closest to `centre`. Pivoting there
 * leaves the view exactly as it is while orbiting feels like it does around the car.
 */
function pivotNearestTo(centre: THREE.Vector3, camera: THREE.PerspectiveCamera, controls: OrbitControls) {
  const sight = controls.target.clone().sub(camera.position).normalize();
  const along = centre.clone().sub(camera.position).dot(sight);
  return camera.position.clone().addScaledVector(sight, along);
}

function currentPose(camera: THREE.PerspectiveCamera, controls: OrbitControls): Pose {
  return { position: camera.position.clone(), target: controls.target.clone() };
}

/** Camera pose for a shot, scaled to the car as it is currently built and to the screen. */
function shotPose(shot: PartShot, car: THREE.Object3D, anchor: THREE.Vector3 | null, screenScale: number): Pose {
  const target = anchor?.clone() ?? estimatedFocus(shot, car);
  const position = target.clone().add(orbitOffset(shot.azimuthDeg, shot.elevationDeg, shot.distanceFt * screenScale));
  return { position, target };
}

/**
 * Swings the camera around what it is looking at rather than straight between
 * the two positions, which would cut through the car going nose to tail.
 */
/** The shot's focus as a fraction of the car's bounds, for parts with no centre of their own. */
function estimatedFocus(shot: PartShot, car: THREE.Object3D) {
  const box = new THREE.Box3().setFromObject(car);
  const halfSize = box.getSize(new THREE.Vector3()).multiplyScalar(0.5);
  return box.getCenter(new THREE.Vector3()).add(new THREE.Vector3(...shot.focus).multiply(halfSize));
}

function blendPoses(from: Pose, to: Pose, amount: number): Pose {
  const target = from.target.clone().lerp(to.target, amount);
  const fromOrbit = new THREE.Spherical().setFromVector3(from.position.clone().sub(from.target));
  const toOrbit = new THREE.Spherical().setFromVector3(to.position.clone().sub(to.target));

  const orbit = new THREE.Spherical(
    THREE.MathUtils.lerp(fromOrbit.radius, toOrbit.radius, amount),
    THREE.MathUtils.lerp(fromOrbit.phi, toOrbit.phi, amount),
    fromOrbit.theta + shortestTurn(fromOrbit.theta, toOrbit.theta) * amount,
  );
  return { position: target.clone().add(new THREE.Vector3().setFromSpherical(orbit)), target };
}

/** Signed angle from one heading to another, the short way round. */
function shortestTurn(from: number, to: number) {
  const turn = (to - from) % (Math.PI * 2);
  if (turn > Math.PI) return turn - Math.PI * 2;
  if (turn < -Math.PI) return turn + Math.PI * 2;
  return turn;
}

function applyPose(camera: THREE.PerspectiveCamera, controls: OrbitControls, pose: Pose) {
  camera.position.copy(pose.position);
  controls.target.copy(pose.target);
}

function easeInOut(t: number) {
  return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
}
