import * as THREE from "three";

import { axleOf, CORNERS } from "@/constants/wheelPositions";
import type { Rake } from "@/types/rake";
import { feetToInches, radiansToDegrees } from "@/utils/unitConversions";

// A white one-foot grid the tires stand on. Ride height moves the wheels, not
// the body, so the axles can sit at different heights. Rather than tilting the
// road to meet them, the car is pitched about the middle of its contact patches
// until both axles touch a level grid, the way rake looks on a real car.

const GRID_RADIUS_FT = 24;
const GRID_SPACING_FT = 1;
const GRID_COLOR = "#ffffff";
const GRID_OPACITY = 0.75;

export interface Ground {
  /** Pitches the car until its tires rest on the grid; reports the rake that took. */
  standOn(car: THREE.Object3D, tires: THREE.Object3D[]): Rake;
  /** Hides only the grid; the car still pitches onto where it would be. */
  setVisible(visible: boolean): void;
  dispose(): void;
}

export function createGround(scene: THREE.Scene): Ground {
  const grid = new THREE.LineSegments(makeGridGeometry(), makeFadingLineMaterial());
  scene.add(grid);

  return {
    standOn(car, tires) {
      const { front, rear } = measureUnpitched(car, tires);
      const pivot = new THREE.Vector2().addVectors(front, rear).multiplyScalar(0.5);
      pitchAbout(car, pivot, -Math.atan2(rear.y - front.y, rear.x - front.x));
      grid.position.set(pivot.x, pivot.y, 0);
      return rakeBetween(front, rear);
    },
    setVisible(visible) {
      grid.visible = visible;
    },
    dispose() {
      scene.remove(grid);
      grid.geometry.dispose();
      grid.material.dispose();
    },
  };
}

// Contact patches in the car's own frame, so a previous pitch doesn't skew them.
function measureUnpitched(car: THREE.Object3D, tires: THREE.Object3D[]) {
  car.position.set(0, 0, 0);
  car.rotation.set(0, 0, 0);
  car.updateMatrixWorld(true);
  return contactPatches(tires);
}

// Rotates the car about a fore-aft/vertical point instead of its origin.
function pitchAbout(car: THREE.Object3D, pivot: THREE.Vector2, angleRad: number): void {
  const turned = pivot.clone().rotateAround(new THREE.Vector2(), angleRad);
  car.rotation.z = angleRad;
  car.position.set(pivot.x - turned.x, pivot.y - turned.y, 0);
}

// Lowest point under each axle, at that axle's fore-aft position.
function contactPatches(tires: THREE.Object3D[]): { front: THREE.Vector2; rear: THREE.Vector2 } {
  const lowest = { front: new THREE.Vector2(0, Infinity), rear: new THREE.Vector2(0, Infinity) };
  const box = new THREE.Box3();
  CORNERS.forEach((corner, index) => {
    const tire = tires[index];
    if (!tire) return;
    box.setFromObject(tire);
    const patch = lowest[axleOf(corner)];
    patch.x = (box.min.x + box.max.x) / 2;
    patch.y = Math.min(patch.y, box.min.y);
  });
  return lowest;
}

// Measured before pitching: the nose drops by however much higher its contact patch sits.
function rakeBetween(front: THREE.Vector2, rear: THREE.Vector2): Rake {
  const noseDropFt = front.y - rear.y;
  return {
    angleDeg: radiansToDegrees(Math.atan2(noseDropFt, Math.abs(rear.x - front.x))),
    noseDropIn: feetToInches(noseDropFt),
  };
}

function makeGridGeometry(): THREE.BufferGeometry {
  const points: number[] = [];
  for (let at = -GRID_RADIUS_FT; at <= GRID_RADIUS_FT; at += GRID_SPACING_FT) {
    points.push(at, 0, -GRID_RADIUS_FT, at, 0, GRID_RADIUS_FT);
    points.push(-GRID_RADIUS_FT, 0, at, GRID_RADIUS_FT, 0, at);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(points, 3));
  // Camera framing and the pan leash size the car from the scene's bounds; an
  // empty box keeps a 48 ft grid out of them. Culling uses the sphere instead.
  geometry.boundingBox = new THREE.Box3();
  geometry.computeBoundingSphere();
  return geometry;
}

// Lines thin out towards the edge so the grid has no hard border.
function makeFadingLineMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: {
      color: { value: new THREE.Color(GRID_COLOR) },
      opacity: { value: GRID_OPACITY },
      radius: { value: GRID_RADIUS_FT },
    },
    vertexShader: `
      varying vec2 vPlane;
      void main() {
        vPlane = position.xz;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform vec3 color;
      uniform float opacity;
      uniform float radius;
      varying vec2 vPlane;
      void main() {
        float fade = 1.0 - smoothstep(radius * 0.3, radius, length(vPlane));
        gl_FragColor = vec4(color, opacity * fade);
      }
    `,
  });
}
