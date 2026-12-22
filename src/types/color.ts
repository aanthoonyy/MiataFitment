export interface Hsv {
  hueDeg: number;
  // Both 0..1.
  saturation: number;
  value: number;
}

export interface ColorPreset {
  key: string;
  hex: string;
  label: string;
}
