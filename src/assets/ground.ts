import * as THREE from "three";

import { axleOf, CORNERS } from "@/constants/wheelPositions";
import type { Rake } from "@/types/rake";
import { feetToInches, radiansToDegrees } from "@/utils/unitConversions";

// A white one-foot grid the tires stand on. Ride height moves the wheels, not
// the body, and the axles can sit at different heights, so the grid is laid
// through the contact patches each time the corners move: level across each
// axle, pitched fore and aft to meet both.

const GRID_RADIUS_FT = 24;
const GRID_SPACING_FT = 1;
const GRID_COLOR = "#ffffff";
const GRID_OPACITY = 0.75;

export interface Ground {
  setVisible(visible: boolean): void;
  /** Lays the grid under the tires and reports the rake it ends up at. */
  standOn(tires: THREE.Object3D[]): Rake;
  dispose(): void;
}

export function createGround(scene: THREE.Scene): Ground {
  const grid = new THREE.LineSegments(makeGridGeometry(), makeFadingLineMaterial());
  grid.visible = false;
  scene.add(grid);

  return {
    setVisible(visible) {
      grid.visible = visible;
    },
    standOn(tires) {
      const { front, rear } = contactPatches(tires);
      grid.position.set((front.x + rear.x) / 2, (front.y + rear.y) / 2, 0);
      grid.rotation.z = Math.atan2(rear.y - front.y, rear.x - front.x);
      return rakeBetween(front, rear);
    },
    dispose() {
      scene.remove(grid);
      grid.geometry.dispose();
      (grid.material as THREE.Material).dispose();
    },
  };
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

// The body never tilts, so the nose is lower exactly where the ground is higher.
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
