import * as THREE from "three";
import type { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

import { narrowScreenScale } from "./cameraMaker";

// Pivot may stray this far past the car's edges, as a fraction of its half-size.
const EDGE_MARGIN = 0.1;
// Within this distance the pivot can roam the whole car; every part shot sits inside it.
const FREE_ROAM_FT = 16;
// The pivot is fully back at the car's middle by the larger of this multiple of
// FREE_ROAM_FT and the starting distance.
const CENTRED_FACTOR = 1.5;
// How quickly a stray pivot floats home: about two-thirds of the way back in this long.
const FLOAT_BACK_SECONDS = 0.18;

/**
 * Keeps the orbit pivot on the car after a pan. Close in, it can go anywhere on
 * the car; zooming out pulls it back toward the middle, so zooming out is the reset.
 * The camera moves with the pivot, so the correction slides the view, never turns it,
 * and it eases in over a few frames so the car floats back rather than snapping.
 */
export function leashPivot(controls: OrbitControls, car: THREE.Box3, startDistance: number, elapsedSeconds: number) {
  const camera = controls.object as THREE.PerspectiveCamera;
  if (car.isEmpty()) return;

  const centre = car.getCenter(new THREE.Vector3());
  const reach = car
    .getSize(new THREE.Vector3())
    .multiplyScalar(
      0.5 *
        (1 + EDGE_MARGIN) *
        roamFreedom(camera.position.distanceTo(controls.target), startDistance, narrowScreenScale(camera.aspect)),
    );

  const allowed = controls.target.clone().clamp(centre.clone().sub(reach), centre.clone().add(reach));
  const correction = allowed.sub(controls.target).multiplyScalar(floatStep(elapsedSeconds));
  if (correction.lengthSq() === 0) return;

  controls.target.add(correction);
  camera.position.add(correction);
}

/**
 * 1 when close enough to roam the whole car, easing to 0 by the point it should be
 * centred. Scaled like close-ups, so a phone's further-back part shots stay free.
 */
function roamFreedom(distance: number, startDistance: number, screenScale: number) {
  const freeRoam = FREE_ROAM_FT * screenScale;
  const centredAt = Math.max(startDistance, freeRoam * CENTRED_FACTOR);
  return 1 - THREE.MathUtils.smoothstep(distance, freeRoam, centredAt);
}

/** Share of the remaining gap to close this frame, independent of frame rate. */
function floatStep(elapsedSeconds: number) {
  return 1 - Math.exp(-elapsedSeconds / FLOAT_BACK_SECONDS);
}
