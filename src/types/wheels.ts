import type * as THREE from "three";

// A .glb wheel design flattened into world space and split into its drawable
// pieces.
export interface WheelPart {
    geometry: THREE.BufferGeometry;
    material: THREE.Material | THREE.Material[];
}

export interface WheelModel {
    parts: WheelPart[];
    // Where this model's hub plate sits, as a fraction of overall width in from
    // the outboard flange. Measured, not configured.
    plateFraction: number;
}

// Where one corner sits on the car before any of the user's settings apply, in feet.
export interface WheelAnchor {
    x: number;
    z: number;
}
