import type * as THREE from "three";
import type { WHEEL_DESIGNS } from "@/constants/wheelDesigns";

// A .glb wheel design flattened into world space and split into its drawable
// pieces.
export interface WheelPart {
  geometry: THREE.BufferGeometry;
  material: THREE.Material | THREE.Material[];
  // The lip and barrel, which change length with wheel size. The rest is rigid.
  isShell: boolean;
}

// Where a design's face sits, measured rather than configured. Depths run
// inboard from the outboard flange, and everything is in units of wheel radius.
export interface WheelFace {
  outerRadius: number;
  front: number;
  // The hub's mounting pad, which offset positions.
  pad: number;
  // Where the outer edge of the face joins the lip and barrel.
  rimFront: number;
  rimBack: number;
}

// Where the drawn shell ends, in units of wheel radius: how far in the lip's
// outer edge sits, and how wide the barrel's inboard end is.
export interface ShellEdges {
  outboardDepth: number;
  inboardRadius: number;
}

export interface WheelModel {
  parts: WheelPart[];
  // Flange to flange, in units of wheel radius.
  width: number;
  face: WheelFace;
  edges: ShellEdges;
}

// Where one corner sits on the car before any of the user's settings apply, in feet.
export interface WheelAnchor {
  x: number;
  z: number;
}

export interface WheelBuild {
  wheel: THREE.Object3D;
  fitted?: Promise<THREE.Object3D>;
  hideFallback?: () => void;
}

export type WheelDesign = (typeof WHEEL_DESIGNS)[number]["value"];
