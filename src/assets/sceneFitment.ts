import type { BodyLoadStatus } from "@/types/bodyLoad";
import * as THREE from "three";

import { createCarBody } from "./body";

import { buildCorners, placeCorners, sameCornerShapes } from "./corners";
import { disposeObject } from "./common/disposeObject";
import { applyWheelFinish } from "./common/wheelMaterials";
import { createGround } from "./ground";
import { CORNERS, WHEEL_POSITION } from "@/constants/wheelPositions";

import type { Rake } from "@/types/rake";
import { bounceCornerRotation } from "@/utils/bounceFrame";
import type { Corners, FitmentSnapshot, SceneAssetError, SceneFitment } from "@/types/scene";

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

    if (dropIn === null) placeCorners(currentCorners, current.settings, current.model, current.arms);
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
      const cornersMoved = !snapshot || next.settings !== snapshot.settings || next.arms !== snapshot.arms;
      snapshot = next;

      body.replaceAppearance(next.model, next.appearance);
      applyWheelFinish(next.appearance.wheels);
      if (cornersChanged) {
        retireCorners();
        corners = buildCorners(next.settings, next.model, next.wheelDesign);
        for (const object of [...corners.wheels, ...corners.tires]) car.add(object);
        // Built on stock arms, and a bounce wouldn't correct that.
        placeCorners(corners, next.settings, next.model, next.arms);
        applyPose();
        installWheels(corners);
      } else if (cornersMoved && corners) {
        // Mid-bounce the pose only turns the wheels, so move them first.
        placeCorners(corners, next.settings, next.model, next.arms);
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
      const tire = corners?.tires[CORNERS.indexOf(WHEEL_POSITION.FRONT_LEFT)];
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
