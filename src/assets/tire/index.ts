import * as THREE from "three";
import type { Settings } from "@/types/settings";

import { rollingDiameter } from "../common/rollingDiameter";
import { axleSettings } from "@/utils/axleSettings";
import { calculateWheelPosition } from "../common/wheelPositionCalculator";
import { mountCarcass } from "./carcass";
import { solveTreadChain } from "./treadChain";
import { tireSection } from "./profile";
import { revolveTire } from "./revolve";
import { rubberMaterial } from "./rubber";
import type { CarModel, WheelPosition } from "@/types/car";

// Keep a sliver of sidewall even on absurd settings, so the profile can't
// invert.
const MIN_SIDEWALL_HEIGHT = 0.5;

function placeOnAxle(tire: THREE.Mesh, position: WheelPosition, settings: Settings, model: CarModel) {
  const { rotation, position: offset } = calculateWheelPosition(position, settings, model);
  tire.rotation.x = rotation.x;
  tire.rotation.z = rotation.z;
  tire.position.x = offset.x;
  tire.position.y = offset.y;
  tire.position.z = offset.z;
}

export function makeTires(position: WheelPosition, settings: Settings, model: CarModel = "na") {
  const { wheelDiameterIn, wheelWidthIn, tireWidthMm, tireAspectRatio } = axleSettings(position, settings);

  const rimRadius = wheelDiameterIn / 2;
  const treadRadius = Math.max(
    rollingDiameter(wheelDiameterIn, tireWidthMm, tireAspectRatio) / 2,
    rimRadius + MIN_SIDEWALL_HEIGHT,
  );

  const carcass = mountCarcass(tireWidthMm, tireAspectRatio, wheelWidthIn);
  const chain = solveTreadChain(carcass, rimRadius, treadRadius);

  const tire = new THREE.Mesh(revolveTire(tireSection(chain, rimRadius)), rubberMaterial());
  placeOnAxle(tire, position, settings, model);
  return tire;
}
