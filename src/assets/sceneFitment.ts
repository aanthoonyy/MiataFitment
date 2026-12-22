import type { BodyLoadStatus } from "@/types/bodyLoad";
import * as THREE from "three";

import { createCarBody } from "./body";
import type { CarAppearance } from "@/utils/carAppearance";
import { buildCorners, placeCorners, sameCornerShapes, type Corners } from "./corners";
import { disposeObject } from "./common/disposeObject";
import { applyWheelFinish } from "./common/wheelMaterials";
import { createGround } from "./ground";
import { CORNERS, WheelPosition, type CarModel } from "@/constants/wheelPositions";
import type { WheelDesign } from "@/constants/wheelDesigns";
import type { Settings } from "@/types/settings";
import type { Rake } from "@/types/rake";
import { bounceCornerRotation } from "@/utils/bounceFrame";

export interface FitmentSnapshot {
  model: CarModel;
  wheelDesign: WheelDesign;
  settings: Settings;
  appearance: CarAppearance;
}

export interface SceneAssetError {
  kind: "car" | "wheel";
  cause: unknown;
}

export interface SceneFitment {
  replaceFitment(next: FitmentSnapshot): void;
  showBounce(bodyDropIn: number | null): void;
  showGround(visible: boolean): void;
  /** Centre of the front wheel on the camera's starting side, once corners exist. */
  frontWheelCentre(): THREE.Vector3 | null;
  dispose(): void;
}

export function createSceneFitment(
  scene: THREE.Scene,
  onAssetError?: (error: SceneAssetError) => void,
  onBodyStatus?: (status: BodyLoadStatus) => void,
  onRake?: (rake: Rake) => void,
): SceneFitment {
  let snapshot: FitmentSnapshot | null = null;
  // Body and corners pitch together onto the ground, so they share one parent.
  const car = new THREE.Group();
  scene.add(car);
  const body = createCarBody(car, (cause) => onAssetError?.({ kind: "car", cause }), onBodyStatus);
  const ground = createGround(scene);
  let corners: Corners | null = null;
  let cornerGeneration = 0;
  let bodyDropIn: number | null = null;
  let disposed = false;

  const assertOpen = () => {
    if (disposed) throw new Error("Scene fitment has been disposed");
  };

  const retireCorners = () => {
    cornerGeneration++;
    if (!corners) return;
    for (const object of [...corners.wheels, ...corners.tires]) {
      car.remove(object);
      disposeObject(object);
    }
    corners = null;
  };

  const applyPose = () => {
    const current = snapshot;
    const currentCorners = corners;
    const dropIn = bodyDropIn;
    if (!current) return;
    body.showBounce(dropIn);
    if (!currentCorners) return;

    if (dropIn === null) placeCorners(currentCorners, current.settings, current.model);
    else
      CORNERS.forEach((corner, index) => {
        const { xRad, zRad } = bounceCornerRotation(corner, current.settings, current.model, dropIn);
        for (const object of [currentCorners.wheels[index], currentCorners.tires[index]]) {
          if (!object) continue;
          object.rotation.x = xRad;
          object.rotation.z = zRad;
        }
      });
    onRake?.(ground.standOn(car, currentCorners.tires));
  };

  const installWheels = (current: Corners) => {
    const generation = cornerGeneration;
    for (const { wheel, fitted, hideFallback } of current.pendingWheels) {
      void fitted
        .then((model) => {
          if (disposed || generation !== cornerGeneration) {
            disposeObject(model);
            return;
          }
          wheel.add(model);
          hideFallback();
        })
        .catch((cause: unknown) => {
          if (!disposed && generation === cornerGeneration) onAssetError?.({ kind: "wheel", cause });
        });
    }
  };

  return {
    replaceFitment(next) {
      assertOpen();
      const carChanged = !snapshot || next.model !== snapshot.model;
      const cornersChanged =
        carChanged ||
        !snapshot ||
        !sameCornerShapes(next.settings, snapshot.settings) ||
        next.wheelDesign !== snapshot.wheelDesign;
      const cornersMoved = !snapshot || next.settings !== snapshot.settings;
      snapshot = next;

      body.replaceAppearance(next.model, next.appearance);
      applyWheelFinish(next.appearance.wheels);
      if (cornersChanged) {
        retireCorners();
        corners = buildCorners(next.settings, next.model, next.wheelDesign);
        for (const object of [...corners.wheels, ...corners.tires]) car.add(object);
        applyPose();
        installWheels(corners);
      } else if (cornersMoved && corners) {
        // Mid-bounce the pose only turns the wheels, so move them first.
        placeCorners(corners, next.settings, next.model);
        applyPose();
      }
    },
    showBounce(nextBodyDropIn) {
      assertOpen();
      bodyDropIn = nextBodyDropIn;
      applyPose();
    },
    showGround(visible) {
      assertOpen();
      ground.setVisible(visible);
    },
    frontWheelCentre() {
      // Tires sit on the wheel centre and are built immediately, unlike the wheel models.
      const tire = corners?.tires[CORNERS.indexOf(WheelPosition.FRONT_LEFT)];
      return tire ? tire.getWorldPosition(new THREE.Vector3()) : null;
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      body.dispose();
      ground.dispose();
      scene.remove(car);
      retireCorners();
      snapshot = null;
    },
  };
}
