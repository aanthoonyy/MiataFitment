import * as THREE from "three";
import { borrowMaterial } from "../common/disposeObject";
import { letteringTexture } from "./lettering";
import { reliefTextures } from "./relief";

const RUBBER_COLOR = "#202227";
// Barely a shade up from the rubber, so it reads as moulded in rather than painted on.
const LETTERING_COLOR = "#2c2e34";
const RUBBER_ROUGHNESS = 0.5;
const RUBBER_METALNESS = 0;
const RUBBER_SPECULAR_INTENSITY = 0.1;
const RELIEF_STRENGTH = 0.8;

// One material for every tire, made once, textures and all. Tires are rebuilt on every settings
// change; a fresh material each time let the old one's disposal free its shader, so every slider
// step recompiled it. Borrowed, so disposeObject leaves it be.
let sharedRubber: THREE.MeshPhysicalMaterial | null = null;

export function rubberMaterial(): THREE.MeshPhysicalMaterial {
  if (sharedRubber) return sharedRubber;
  const { normalMap, occlusionMap } = reliefTextures();
  sharedRubber = new THREE.MeshPhysicalMaterial({
    map: letteringTexture(RUBBER_COLOR, LETTERING_COLOR),
    normalMap,
    normalScale: new THREE.Vector2(RELIEF_STRENGTH, RELIEF_STRENGTH),
    aoMap: occlusionMap,
    roughness: RUBBER_ROUGHNESS,
    metalness: RUBBER_METALNESS,
    specularIntensity: RUBBER_SPECULAR_INTENSITY,
  });
  borrowMaterial(sharedRubber);
  return sharedRubber;
}
