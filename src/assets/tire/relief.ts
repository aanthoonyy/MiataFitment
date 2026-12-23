import * as THREE from "three";
import { RELIEF_CROWN_START, RELIEF_SHOULDER_START } from "@/constants/tireSkin";

// --- ribs and tread, drawn once as a height map ----------------------------
//
// One tile runs from the bead (row 0) to the middle of the tread (last row) and repeats around
// the tire. It is kept coarse: anything finer than this shimmers from where the car is seen.

const AROUND_PX = 256;
const ACROSS_PX = 512;
const ANISOTROPY = 8;
const CHANNELS = 4;
// Slope of a height step of 1 over one texel; shallower steps come out proportionally flatter.
const NORMAL_STEEPNESS = 6;

// Rings on the sidewall as [centre, half width, height], in fractions of the sidewall: the raised
// rim protector and the crease above it, then shallow grooves that leave ribs under the shoulder.
// The lettering has the middle to itself.
const SIDEWALL_RINGS = [
  [0.075, 0.045, 1],
  [0.15, 0.012, -0.5],
  [0.845, 0.01, -0.5],
  [0.89, 0.01, -0.5],
  [0.935, 0.01, -0.5],
] as const;

// The grooves round the tread as [centre, half width], in fractions from its edge to its middle.
const TREAD_GROOVES = [
  [0.3, 0.05],
  [0.74, 0.05],
] as const;
// The cuts across it: how far up the tile each set starts and ends, how many to a tile, how wide,
// and how far round they lean. The centre rib is left whole.
const TREAD_CUTS = [
  { from: 0.47, to: 0.665, perTile: 2, halfWidth: 0.045, lean: 0.25 },
  { from: 0.69, to: 0.87, perTile: 2, halfWidth: 0.025, lean: 0.9 },
] as const;
const CUT_DEPTH = 0.8;
const EDGE_SOFTNESS = 0.012;

// Light that reaches the bottom of the deepest groove.
const GROOVE_FLOOR_LIGHT = 0.12;

/** 1 within `halfWidth` of the centre, easing to 0 just outside it. */
const stripe = (distance: number, halfWidth: number) =>
  1 - THREE.MathUtils.smoothstep(Math.abs(distance), halfWidth, halfWidth + EDGE_SOFTNESS);

/** Signed distance to the nearest whole number. */
const fromNearestWhole = (value: number) => value - Math.round(value);

function ringHeight(across: number): number {
  const up = across / RELIEF_SHOULDER_START;
  return SIDEWALL_RINGS.reduce((sum, [centre, halfWidth, height]) => sum + height * stripe(up - centre, halfWidth), 0);
}

function grooveDepth(around: number, across: number): number {
  const inFromEdge = (across - RELIEF_CROWN_START) / (1 - RELIEF_CROWN_START);
  const grooves = TREAD_GROOVES.map(([centre, halfWidth]) => stripe(inFromEdge - centre, halfWidth));
  const cuts = TREAD_CUTS.map(({ from, to, perTile, halfWidth, lean }) => {
    if (across < from || across > to) return 0;
    const fromCut = fromNearestWhole(around * perTile + (across - from) * lean) / perTile;
    return CUT_DEPTH * stripe(fromCut, halfWidth);
  });
  return Math.max(...grooves, ...cuts);
}

/** Height of the rubber above or below its smooth surface, both given as fractions of the tile. */
const heightAt = (around: number, across: number) => ringHeight(across) - grooveDepth(around, across);

function tileTexture(texels: Uint8Array): THREE.DataTexture {
  const texture = new THREE.DataTexture(texels, AROUND_PX, ACROSS_PX);
  texture.channel = 1;
  texture.wrapS = THREE.RepeatWrapping;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.anisotropy = ANISOTROPY;
  texture.needsUpdate = true;
  return texture;
}

/** The same relief twice: which way its surfaces face, and how much light its grooves let in. */
export function reliefTextures(): { normalMap: THREE.Texture; occlusionMap: THREE.Texture } {
  const normals = new Uint8Array(AROUND_PX * ACROSS_PX * CHANNELS);
  const light = new Uint8Array(AROUND_PX * ACROSS_PX * CHANNELS);
  const normal = new THREE.Vector3();
  for (let row = 0; row < ACROSS_PX; row++) {
    for (let column = 0; column < AROUND_PX; column++) {
      const around = column / AROUND_PX;
      const across = row / ACROSS_PX;
      const height = heightAt(around, across);
      normal
        .set(
          (height - heightAt(around + 1 / AROUND_PX, across)) * NORMAL_STEEPNESS,
          (height - heightAt(around, across + 1 / ACROSS_PX)) * NORMAL_STEEPNESS,
          1,
        )
        .normalize()
        .addScalar(1)
        .multiplyScalar(255 / 2);
      const at = (row * AROUND_PX + column) * CHANNELS;
      normals.set([normal.x, normal.y, normal.z, 255], at);
      light.fill(255 * THREE.MathUtils.lerp(1, GROOVE_FLOOR_LIGHT, Math.max(-height, 0)), at, at + CHANNELS);
    }
  }
  return { normalMap: tileTexture(normals), occlusionMap: tileTexture(light) };
}
