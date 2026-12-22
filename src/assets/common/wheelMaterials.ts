import * as THREE from "three";
import { DEFAULT_WHEEL_FINISH, SURFACE_MATERIALS, WHEEL_PARTS } from "@/constants/wheelFinish";
import { borrowMaterial } from "./disposeObject";
import type { WheelFinish, WheelPartRole } from "@/types/appearance";

// One material per part, shared by every design and every corner, and recoloured
// in place: picking a colour then costs no refit and no shader recompile.
const materials = new Map<WheelPartRole, THREE.MeshPhysicalMaterial>();

export function wheelPartMaterial(role: WheelPartRole): THREE.MeshPhysicalMaterial {
  let material = materials.get(role);
  if (!material) {
    material = new THREE.MeshPhysicalMaterial({ side: THREE.DoubleSide });
    material.clearcoatRoughness = 0.03;
    borrowMaterial(material);
    materials.set(role, material);
    finishMaterial(material, DEFAULT_WHEEL_FINISH[role]);
  }
  return material;
}

function finishMaterial(material: THREE.MeshPhysicalMaterial, finish: WheelFinish[WheelPartRole]) {
  const surface = SURFACE_MATERIALS[finish.surface];
  material.color.set(finish.hex);
  material.metalness = surface.metalness;
  material.roughness = surface.roughness;
  material.clearcoat = surface.clearcoat;
}

export function applyWheelFinish(finish: WheelFinish): void {
  for (const role of WHEEL_PARTS) finishMaterial(wheelPartMaterial(role), finish[role]);
}
