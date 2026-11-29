import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';


// A longer lens than the old 75° flattens the wide-angle bulge on the nose.
const FIELD_OF_VIEW_DEG = 38;
// Front three-quarter, just above headlight height: angle off the car's side
// toward its nose, and how far the camera looks down.
const START_AZIMUTH_DEG = 58;
const START_ELEVATION_DEG = 9;
// Scene the camera should fit on first load, with breathing room around the car.
const FRAME_WIDTH_FT = 15;
const FRAME_HEIGHT_FT = 14;
// Orbit feel. Damping adds a short glide after letting go; the tilt range keeps the
// camera between ground level and a high three-quarter, where stance still reads.
const ORBIT_DAMPING = 0.08;
const HIGHEST_VIEW_DEG = 70;
const LOWEST_VIEW_DEG = 1;
// Closest is just outside the bodywork, under the tightest part shot; furthest is
// a multiple of the starting distance so the car never shrinks to a speck.
const MIN_DISTANCE_FT = 7;
const MAX_DISTANCE_FACTOR = 2;
// Screen shape close-up distances are tuned for; narrower screens back off to keep
// the same width of car in view.
const CLOSE_UP_TUNED_ASPECT = 0.8;
// Rough centre of the car before its real bounds are known; aimAtCentre corrects it.
const INITIAL_TARGET = new THREE.Vector3(0, -3, 0);

export function makeCamera(renderer: THREE.WebGLRenderer) {
    const aspect = window.innerWidth / window.innerHeight;
    const camera = new THREE.PerspectiveCamera(FIELD_OF_VIEW_DEG, aspect, 0.1, 1000);
    const startDistance = framingDistance(aspect);
    camera.position.copy(INITIAL_TARGET).add(orbitOffset(START_AZIMUTH_DEG, START_ELEVATION_DEG, startDistance));

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.target.copy(INITIAL_TARGET);
    keepOrbitOnTheCar(controls, startDistance);
    controls.update();

    return {camera, controls, startDistance};
}

/** Rotate, zoom and pan with momentum. Panning is kept on the car by leashPivot. */
function keepOrbitOnTheCar(controls: OrbitControls, startDistance: number) {
    controls.enableDamping = true;
    controls.dampingFactor = ORBIT_DAMPING;
    controls.minPolarAngle = THREE.MathUtils.degToRad(90 - HIGHEST_VIEW_DEG);
    controls.maxPolarAngle = THREE.MathUtils.degToRad(90 - LOWEST_VIEW_DEG);
    controls.minDistance = MIN_DISTANCE_FT;
    controls.maxDistance = startDistance * MAX_DISTANCE_FACTOR;
}

/** How much further back close-ups sit on a screen narrower than they were tuned for. */
export function narrowScreenScale(aspect: number) {
    return Math.max(1, CLOSE_UP_TUNED_ASPECT / aspect);
}

/** How far back the camera sits so the frame fits whichever screen edge is tighter. */
function framingDistance(aspect: number) {
    const halfVertical = THREE.MathUtils.degToRad(FIELD_OF_VIEW_DEG) / 2;
    const fitHeight = FRAME_HEIGHT_FT / 2 / Math.tan(halfVertical);
    const fitWidth = FRAME_WIDTH_FT / 2 / (Math.tan(halfVertical) * aspect);
    return Math.max(fitHeight, fitWidth);
}

/** Camera position relative to what it looks at: out the side, swung toward the nose (−x), raised. */
export function orbitOffset(azimuthDeg: number, elevationDeg: number, distance: number) {
    const azimuth = THREE.MathUtils.degToRad(azimuthDeg);
    const elevation = THREE.MathUtils.degToRad(elevationDeg);
    return new THREE.Vector3(
        -Math.sin(azimuth) * Math.cos(elevation),
        Math.sin(elevation),
        Math.cos(azimuth) * Math.cos(elevation),
    ).multiplyScalar(distance);
}

/**
 * Re-aims the camera at the middle of everything in `subject`, keeping the
 * current angle and distance. Moves the orbit pivot there too, so dragging
 * spins the car around its own centre.
 */
export function aimAtCentre(camera: THREE.PerspectiveCamera, controls: OrbitControls, subject: THREE.Object3D) {
    const box = new THREE.Box3().setFromObject(subject);
    if (box.isEmpty()) return;

    const shift = box.getCenter(new THREE.Vector3()).sub(controls.target);
    camera.position.add(shift);
    controls.target.add(shift);
    controls.update();
}
