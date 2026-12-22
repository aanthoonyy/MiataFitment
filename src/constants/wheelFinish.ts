// The separately colourable pieces of a wheel. These are the mesh names
// scripts/split-wheel-parts.py writes into each .glb, so the two must agree.
// A design that hasn't been split yet is all face. The barrel is modelled
// separately but always takes the lip's colour, as on a real multi-piece wheel.
export const WHEEL_PARTS = ["face", "lip", "hardware"] as const;
export type WheelPartRole = (typeof WHEEL_PARTS)[number];

export const WHEEL_PART_MESH_NAMES: Record<string, WheelPartRole> = {
  Face: "face",
  Lip: "lip",
  Barrel: "lip",
  Hardware: "hardware",
};

// The pieces the fitter stretches to suit a wheel's width and offset.
export const SHELL_MESH_NAMES: ReadonlySet<string> = new Set(["Lip", "Barrel"]);

export const WHEEL_SURFACES = ["chrome", "gloss", "satin"] as const;
export type WheelSurface = (typeof WHEEL_SURFACES)[number];

export interface WheelPartFinish {
  hex: string;
  surface: WheelSurface;
}

export type WheelFinish = Record<WheelPartRole, WheelPartFinish>;

// Chrome is the finish every design was authored in, converted from the
// Miata_Wheel_Chrome baseColorFactor, so the default look is unchanged.
const AUTHORED_CHROME: WheelPartFinish = { hex: "#f1f4f6", surface: "chrome" };

export const DEFAULT_WHEEL_FINISH: WheelFinish = {
  face: AUTHORED_CHROME,
  lip: AUTHORED_CHROME,
  hardware: AUTHORED_CHROME,
};

export const SURFACE_MATERIALS: Record<
  WheelSurface,
  { metalness: number; roughness: number; clearcoat: number }
> = {
  chrome: { metalness: 1, roughness: 0.06, clearcoat: 0.25 },
  gloss: { metalness: 0.3, roughness: 0.3, clearcoat: 1 },
  satin: { metalness: 0.4, roughness: 0.55, clearcoat: 0 },
};

export const WHEEL_COLOR_PRESETS = [
  { key: "silver", hex: "#c8ccd0" },
  { key: "gunmetal", hex: "#3c4045" },
  { key: "black", hex: "#141414" },
  { key: "white", hex: "#eeeeee" },
  { key: "bronze", hex: "#8c6a3c" },
  { key: "gold", hex: "#c9a24a" },
  { key: "red", hex: "#b31818" },
] as const;
