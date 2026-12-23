import * as THREE from "three";
import { createStudioEnvironment } from "./studioEnvironment";
import { disposeObject } from "./common/disposeObject";

const REFLECTION_BLUR_RAD = 0.01;

function studioReflections(renderer: THREE.WebGLRenderer): THREE.WebGLRenderTarget {
  const pmrem = new THREE.PMREMGenerator(renderer);
  const studio = createStudioEnvironment();
  const reflections = pmrem.fromScene(studio, REFLECTION_BLUR_RAD);
  disposeObject(studio);
  pmrem.dispose();
  return reflections;
}

export function setUpLighting(scene: THREE.Scene, renderer: THREE.WebGLRenderer): () => void {
  let reflections = studioReflections(renderer);
  scene.environment = reflections.texture;

  // The reflections exist only in GPU memory. three re-uploads everything else after a lost
  // context, but these come back black and leave the car dark until they are drawn again.
  // The old ones went with the old context, so there is nothing left to dispose.
  const redrawReflections = () => {
    reflections = studioReflections(renderer);
    scene.environment = reflections.texture;
  };
  renderer.domElement.addEventListener("webglcontextrestored", redrawReflections);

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
    renderer.domElement.removeEventListener("webglcontextrestored", redrawReflections);
    reflections.dispose();
    scene.environment = null;
    scene.remove(keyLight, fillLight, rimLight);
  };
}
