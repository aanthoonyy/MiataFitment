import * as THREE from "three";

import { degreesToRadians } from "@/utils/unitConversions";

// Soap bubbles drifting in a ring well behind the car. They live in the scene
// rather than over it, so orbiting the camera swings them past with real
// parallax. Each bubble wanders around its own home point; the drift runs in the
// vertex shader, so the whole field is one draw call with no per-frame CPU work.

const BUBBLE_COUNT = 70;
// Further out than the camera can pull back, so no bubble ever sits in front of the car.
const RING_INNER_FT = 75;
const RING_OUTER_FT = 150;
const LOWEST_FT = -2;
const HIGHEST_FT = 55;
const SMALLEST_RADIUS_FT = 1.2;
const LARGEST_RADIUS_FT = 5;
// How far a bubble strays from home, and how long one lazy loop takes.
const DRIFT_FT = 4;
const DRIFT_PERIOD_S = 14;
// Fixed seed so the field looks the same on every load.
const SEED = 1987;

export interface Bubbles {
  step(elapsedSeconds: number): void;
  /** Point sizes are in pixels, so they need the canvas height and lens. */
  resize(drawingBufferHeight: number, camera: THREE.PerspectiveCamera): void;
  setVisible(visible: boolean): void;
  dispose(): void;
}

export function createBubbles(scene: THREE.Scene): Bubbles {
  const { material, time, pixelsPerFoot } = makeBubbleMaterial();
  const points = new THREE.Points(makeBubbleGeometry(), material);
  // Drawn after the car and grid so their edges blend over both.
  points.renderOrder = 1;
  scene.add(points);

  const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  return {
    step(elapsedSeconds) {
      if (!still) time.value += elapsedSeconds;
    },
    resize(drawingBufferHeight, camera) {
      const halfFov = degreesToRadians(camera.fov) / 2;
      pixelsPerFoot.value = drawingBufferHeight / (2 * Math.tan(halfFov));
    },
    setVisible(visible) {
      points.visible = visible;
    },
    dispose() {
      scene.remove(points);
      points.geometry.dispose();
      material.dispose();
    },
  };
}

function makeBubbleGeometry(): THREE.BufferGeometry {
  const random = seededRandom(SEED);
  const homes: number[] = [];
  const radii: number[] = [];
  const phases: number[] = [];
  for (let i = 0; i < BUBBLE_COUNT; i++) {
    const angle = random() * Math.PI * 2;
    // Square root spreads them evenly over the ring's area, not bunched at the inner edge.
    const distance = Math.sqrt(THREE.MathUtils.lerp(RING_INNER_FT ** 2, RING_OUTER_FT ** 2, random()));
    homes.push(
      Math.cos(angle) * distance,
      THREE.MathUtils.lerp(LOWEST_FT, HIGHEST_FT, random()),
      Math.sin(angle) * distance,
    );
    // Squared so small bubbles outnumber big ones.
    radii.push(THREE.MathUtils.lerp(SMALLEST_RADIUS_FT, LARGEST_RADIUS_FT, random() ** 2));
    phases.push(random() * Math.PI * 2, random() * Math.PI * 2, random() * Math.PI * 2);
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(homes, 3));
  geometry.setAttribute("radius", new THREE.Float32BufferAttribute(radii, 1));
  geometry.setAttribute("phase", new THREE.Float32BufferAttribute(phases, 3));
  // Same trick as the ground grid: camera framing and the pan leash size the car
  // from the scene's bounds, and a 300 ft ring of bubbles must stay out of them.
  geometry.boundingBox = new THREE.Box3();
  geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), RING_OUTER_FT + HIGHEST_FT);
  return geometry;
}

// Matches the old CSS bubbles: a bright highlight up and to the left, a faint
// blue body and a whiter rim.
function makeBubbleMaterial() {
  // Kept by name so the scene can drive them; the material holds these same objects.
  const time = { value: 0 };
  const pixelsPerFoot = { value: 1 };
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: {
      time,
      pixelsPerFoot,
      drift: { value: DRIFT_FT },
      speed: { value: (Math.PI * 2) / DRIFT_PERIOD_S },
    },
    vertexShader: `
      attribute float radius;
      attribute vec3 phase;
      uniform float time;
      uniform float pixelsPerFoot;
      uniform float drift;
      uniform float speed;
      void main() {
        // Three sines at unrelated rates trace a loop that never quite repeats.
        vec3 wander = vec3(
          sin(time * speed * 0.7 + phase.x),
          sin(time * speed + phase.y),
          sin(time * speed * 0.5 + phase.z)
        ) * drift;
        vec4 view = modelViewMatrix * vec4(position + wander, 1.0);
        gl_Position = projectionMatrix * view;
        gl_PointSize = 2.0 * radius * pixelsPerFoot / -view.z;
      }
    `,
    fragmentShader: `
      void main() {
        vec2 p = gl_PointCoord * 2.0 - 1.0;
        float r = length(p);
        if (r > 1.0) discard;
        float edge = 1.0 - smoothstep(0.92, 1.0, r);
        float rim = smoothstep(0.6, 0.97, r) * 0.55;
        float body = 0.12;
        float highlight = 1.0 - smoothstep(0.0, 0.28, distance(p, vec2(-0.4, 0.44)));
        vec3 color = mix(vec3(0.59, 0.84, 1.0), vec3(1.0), clamp(rim * 1.6 + highlight, 0.0, 1.0));
        float alpha = (body + rim + highlight * 0.85) * edge;
        gl_FragColor = vec4(color, alpha);
      }
    `,
  });
  return { material, time, pixelsPerFoot };
}

// mulberry32: tiny, fast and good enough for scattering decorations.
function seededRandom(seed: number): () => number {
  let state = seed;
  return () => {
    state = (state + 0x6d2b79f5) | 0;
    let t = Math.imul(state ^ (state >>> 15), 1 | state);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
