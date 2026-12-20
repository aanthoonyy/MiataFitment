import * as THREE from "three";
import type { Settings } from "@/types/settings";
import type { CarModel, WheelPosition } from "@/constants/wheelPositions";
import rollingDiameter from "../common/rollingDiameter";
import { axleSettings } from "../common/axleSettings";
import { calculateWheelPosition } from "../common/wheelPositionCalculator";
import { mountCarcass } from "./carcass";
import { solveTreadChain } from "./treadChain";
import { tireProfile } from "./profile";
import { borrowMaterial } from "../common/disposeObject";

// Keep a sliver of sidewall even on absurd settings, so the profile can't
// invert.
const MIN_SIDEWALL_HEIGHT = 0.5;

const LATHE_SEGMENTS = 64;

const TIRE_COLOR = 0x202227;
const TIRE_ROUGHNESS = 0.5;
const TIRE_METALNESS = 0;
const TIRE_SPECULAR_INTENSITY = 0.1;

// One material for every tire, made once. Tires are rebuilt on every settings
// change; a fresh material each time let the old one's disposal free its shader,
// so every slider step recompiled it. Borrowed, so disposeObject leaves it be.
let tireMaterial: THREE.MeshPhysicalMaterial | null = null;

function makeTireMaterial() {
    if (tireMaterial) return tireMaterial;
    tireMaterial = new THREE.MeshPhysicalMaterial({ color: TIRE_COLOR });
    tireMaterial.roughness = TIRE_ROUGHNESS;
    tireMaterial.metalness = TIRE_METALNESS;
    tireMaterial.specularIntensity = TIRE_SPECULAR_INTENSITY;
    borrowMaterial(tireMaterial);
    return tireMaterial;
}

function placeOnAxle(
    tire: THREE.Mesh,
    position: WheelPosition,
    settings: Settings,
    model: CarModel,
) {
    const { rotation, position: offset } = calculateWheelPosition(
        position,
        settings,
        model,
    );
    tire.rotation.x = rotation.x;
    tire.rotation.z = rotation.z;
    tire.position.x = offset.x;
    tire.position.y = offset.y;
    tire.position.z = offset.z;
}

export function makeTires(
    position: WheelPosition,
    settings: Settings,
    model: CarModel = "na",
) {
    const { wheelDiameterIn, wheelWidthIn, tireWidthMm, tireAspectRatio } = axleSettings(
        position,
        settings,
    );

    const rimRadius = wheelDiameterIn / 2;
    const treadRadius = Math.max(
        rollingDiameter(wheelDiameterIn, tireWidthMm, tireAspectRatio) / 2,
        rimRadius + MIN_SIDEWALL_HEIGHT,
    );

    const carcass = mountCarcass(tireWidthMm, tireAspectRatio, wheelWidthIn);
    const chain = solveTreadChain(carcass, rimRadius, treadRadius);

    const tire = new THREE.Mesh(
        new THREE.LatheGeometry(tireProfile(chain, rimRadius), LATHE_SEGMENTS),
        makeTireMaterial(),
    );
    placeOnAxle(tire, position, settings, model);
    return tire;
}
