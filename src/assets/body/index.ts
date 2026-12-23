import type { BodyLoadStatus } from "@/types/bodyLoad";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import {
  ARCH_MESH_NAMES,
  BODY_SLOTS,
  bodyPartModelPath,
  cutArchModelPath,
  shellModelPath,
} from "@/constants/bodyParts";

import { AXLES } from "@/constants/wheelPositions";
import { shellFit } from "@/constants/chassisSpecs";
import { STOCK_RIDE_HEIGHT } from "@/utils/suspensionGeometry";
import { inchesToFeet } from "@/utils/unitConversions";
import { disposeObject } from "../common/disposeObject";
import type { Axle, CarModel } from "@/types/car";
import type { CarAppearance, CarPaint } from "@/types/appearance";
import type { LoadedPart } from "@/types/scene";

const CUT_ARCH_KEYS: Record<Axle, string> = { front: "cutArchFront", rear: "cutArchRear" };
const PAINT_MATERIAL_PREFIX = "Miata_Paint_";
const CHASSIS_ROTATION_Y_RAD = Math.PI / 2;
// Approximate metal flake without losing the diffuse base colour.
const METALLIC_FINISH = { metalness: 0.7, roughness: 0.15 };
const SOLID_FINISH = { metalness: 0, roughness: 0.08 };
const CLEAR_COAT = { clearcoat: 1, clearcoatRoughness: 0 };

function paintModel(object: THREE.Object3D, paint: CarPaint) {
  object.traverse((child) => {
    if (!(child instanceof THREE.Mesh)) return;
    for (const material of Array.isArray(child.material) ? child.material : [child.material]) {
      if (!(material instanceof THREE.MeshPhysicalMaterial) || !material.name.startsWith(PAINT_MATERIAL_PREFIX))
        continue;
      material.setValues({ ...CLEAR_COAT, ...(paint.metallic ? METALLIC_FINISH : SOLID_FINISH), color: paint.hex });
    }
  });
}

function desiredPaths(model: CarModel, appearance: CarAppearance): Map<string, string | null> {
  return new Map([
    ["shell", shellModelPath(model)],
    ...BODY_SLOTS.map((slot): [string, string | null] => [
      slot,
      bodyPartModelPath(model, slot, appearance.parts[slot]),
    ]),
    ...AXLES.map((axle): [string, string | null] => [
      CUT_ARCH_KEYS[axle],
      cutArchModelPath(model, axle, appearance.parts),
    ]),
  ]);
}

function hideCutArches(chassis: THREE.Object3D, loaded: ReadonlyMap<string, LoadedPart>) {
  for (const axle of AXLES) {
    const stockArch = chassis.getObjectByName(ARCH_MESH_NAMES[axle]);
    if (stockArch) stockArch.visible = !loaded.has(CUT_ARCH_KEYS[axle]);
  }
}

// Shell files run x across the car, y up and the nose towards negative z.
function fitChassis(chassis: THREE.Object3D, model: CarModel) {
  const { widthScale, lengthScale, xFt, yFt, noseDownRad } = shellFit(model, STOCK_RIDE_HEIGHT);
  chassis.scale.set(widthScale, lengthScale, lengthScale);
  chassis.position.set(xFt, yFt, 0);
  chassis.rotation.x = -noseDownRad;
}

export function createCarBody(
  parent: THREE.Object3D,
  onError: (cause: unknown) => void,
  onStatus?: (status: BodyLoadStatus) => void,
) {
  const root = new THREE.Group();
  const chassis = new THREE.Group();
  // Tilt about the car's own cross axis before turning it to face down the scene.
  chassis.rotation.order = "YXZ";
  chassis.rotation.y = CHASSIS_ROTATION_Y_RAD;
  root.add(chassis);
  parent.add(root);

  const loader = new GLTFLoader();
  const loaded = new Map<string, LoadedPart>();
  let paint: CarPaint;
  let generation = 0;
  let pendingKey: string | null = null;
  let disposed = false;

  const reportStatus = (phase: BodyLoadStatus["phase"]) => {
    onStatus?.({ phase, hasBody: loaded.has("shell") });
  };

  const repaint = () => {
    for (const part of loaded.values()) paintModel(part.object, paint);
  };

  const replaceParts = async (model: CarModel, paths: Map<string, string | null>, key: string) => {
    const request = ++generation;
    pendingKey = key;
    const changed = [...paths].filter(([slot, path]) => (loaded.get(slot)?.path ?? null) !== path);
    if (changed.length === 0) {
      // Models can share a shell file without sharing a chassis.
      if (loaded.has("shell")) fitChassis(chassis, model);
      pendingKey = null;
      reportStatus("ready");
      return;
    }
    reportStatus("loading");
    const results = await Promise.allSettled(
      changed.map(async ([slot, path]) => ({
        slot,
        path,
        object: path ? (await loader.loadAsync(path)).scene : null,
      })),
    );
    const failure = results.find((result) => result.status === "rejected");
    if (disposed || request !== generation || failure) {
      for (const result of results) {
        if (result.status === "fulfilled" && result.value.object) disposeObject(result.value.object);
      }
      if (!disposed && request === generation) {
        pendingKey = null;
        if (failure?.status === "rejected") {
          reportStatus("error");
          onError(failure.reason);
        }
      }
      return;
    }

    // Commit the whole compatible selection together, after every new part is ready.
    fitChassis(chassis, model);
    for (const result of results) {
      if (result.status !== "fulfilled") continue;
      const { slot, path, object } = result.value;
      const previous = loaded.get(slot);
      if (previous) {
        chassis.remove(previous.object);
        disposeObject(previous.object);
        loaded.delete(slot);
      }
      if (object && path) {
        paintModel(object, paint);
        chassis.add(object);
        loaded.set(slot, { path, object });
      }
    }
    hideCutArches(chassis, loaded);
    pendingKey = null;
    reportStatus("ready");
  };

  return {
    replaceAppearance(model: CarModel, appearance: CarAppearance) {
      if (disposed) throw new Error("Car body has been disposed");
      paint = appearance.paint;
      repaint();
      const paths = desiredPaths(model, appearance);
      const key = JSON.stringify([...paths]);
      if (pendingKey !== key) void replaceParts(model, paths, key);
    },
    showBounce(bodyDropIn: number | null) {
      root.position.y = bodyDropIn === null ? 0 : -inchesToFeet(bodyDropIn);
    },
    dispose() {
      if (disposed) return;
      disposed = true;
      generation++;
      parent.remove(root);
      disposeObject(root);
      root.clear();
      loaded.clear();
    },
  };
}
