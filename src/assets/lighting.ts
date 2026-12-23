import * as THREE from "three";
import { createStudioEnvironment } from "./studioEnvironment";
import { disposeObject } from "./common/disposeObject";

export function setUpLighting(scene: THREE.Scene, renderer: THREE.WebGLRenderer): () => void {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const studio = createStudioEnvironment();
  const envRT = pmrem.fromScene(studio, 0.01);
  disposeObject(studio);
  scene.environment = envRT.texture;
  pmrem.dispose();

  const keyLight = new THREE.DirectionalLight(0xffffff, 1.2);
  keyLight.position.set(5, 5, 5);
  keyLight.castShadow = true;
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0xffffff, 0.35);
  fillLight.position.set(-5, 5, 5);
  scene.add(fillLight);

  const rimLight = new THREE.DirectionalLight(0xffffff, 0.6);
  rimLight.position.set(0, 5, -5);
  scene.add(rimLight);

  return () => {
    envRT.dispose();
    scene.environment = null;
    scene.remove(keyLight, fillLight, rimLight);
  };
}
