import * as THREE from "three";

const SURROUNDINGS = { sky: 0.32, floor: 0.1 };
const FLOOR_Y = -1.5;
// Light panels as [size], [position], brightness. Each faces the car in the middle.
const PANELS: readonly { size: [number, number]; position: [number, number, number]; brightness: number }[] = [
  { size: [14, 1.6], position: [0, 9, 3.5], brightness: 14 },
  { size: [14, 1.6], position: [0, 9, -3.5], brightness: 14 },
  { size: [16, 1.2], position: [0, 3.5, 11], brightness: 7 },
  { size: [16, 1.2], position: [0, 3.5, -11], brightness: 7 },
  { size: [6, 1.5], position: [-12, 4, 0], brightness: 6 },
  { size: [6, 1.5], position: [12, 4, 0], brightness: 6 },
];

function glowing(brightness: number): THREE.MeshBasicMaterial {
  return new THREE.MeshBasicMaterial({ color: new THREE.Color().setScalar(brightness), side: THREE.DoubleSide });
}

/** A dark photo studio with strip lights, so gloss paint has crisp highlights to reflect. */
export function createStudioEnvironment(): THREE.Scene {
  const studio = new THREE.Scene();
  studio.add(new THREE.Mesh(new THREE.SphereGeometry(20, 32, 16), glowing(SURROUNDINGS.sky)));
  const floor = new THREE.Mesh(new THREE.CircleGeometry(20, 32), glowing(SURROUNDINGS.floor));
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = FLOOR_Y;
  studio.add(floor);
  for (const { size, position, brightness } of PANELS) {
    const panel = new THREE.Mesh(new THREE.PlaneGeometry(...size), glowing(brightness));
    panel.position.set(...position);
    panel.lookAt(0, 0, 0);
    studio.add(panel);
  }
  return studio;
}
