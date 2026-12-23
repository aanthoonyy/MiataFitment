import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { LETTERING_ASPECT, RELIEF_CROWN_START, RELIEF_SHOULDER_START } from "@/constants/tireSkin";
import { inchesToFeet } from "@/utils/unitConversions";
import { distancesAlong } from "./profile";
import type { LetteringBand, TextureRow, TireSection } from "@/types/tire";

// --- spinning the section into a tire, and laying the textures on it -------
//
// The first set of texture coordinates carries the lettering, which has to keep its proportions
// on any size of tire. The second carries the ribs and tread, which repeat around it.

const HALF_TURN_SEGMENTS = 32;
// The lathe's angle for the top of the tire once it stands on the axle, and for the bottom.
const LETTERING_CENTRES_RAD = [Math.PI, 0];

// Room the lettering's texture gets on the sidewall, clear of the rim protector and shoulder ribs.
const LETTERING_SHARE_OF_SIDEWALL = 0.62;
// Longer than this and the ends of the word tip over too far to read.
const MAX_LETTERING_ARC_RAD = 1.6;
// Any smaller and the letters are specks, so a very thin sidewall goes without.
const MIN_LETTERING_HEIGHT_FT = inchesToFeet(0.5);
// The texture's edges are blank and clamped, so anywhere past them shows bare rubber.
const OFF_THE_LETTERING = 2;

// Length of tread one repeat of the relief covers.
const TREAD_REPEAT_FT = inchesToFeet(2.6);

/** The largest lettering that fits the middle of the sidewall, or null if that is too small to read. */
export function letteringBand({ points, sidewallFt }: TireSection): LetteringBand | null {
  const distancesFt = distancesAlong(points);
  const radiusAt = (distanceFt: number) => points[distancesFt.findIndex((along) => along >= distanceFt)]?.x ?? 0;

  const centreFt = sidewallFt / 2;
  const radiusFt = radiusAt(centreFt);
  // What shows from beside the car. A stretched sidewall leans back, so it is longer than it looks.
  const seenFt = radiusAt(sidewallFt) - radiusAt(0);
  const heightFt = Math.min(
    seenFt * LETTERING_SHARE_OF_SIDEWALL,
    (MAX_LETTERING_ARC_RAD * radiusFt) / LETTERING_ASPECT,
  );
  if (heightFt < MIN_LETTERING_HEIGHT_FT) return null;
  return { centreFt, heightFt, arcRad: (heightFt * LETTERING_ASPECT) / radiusFt };
}

/** How far up the relief texture a point is, from 0 at the bead to 1 at the middle of the tread. */
function reliefHeight(fromBeadFt: number, middleFt: number, { sidewallFt, shoulderFt }: TireSection): number {
  const { mapLinear } = THREE.MathUtils;
  const crownFt = sidewallFt + shoulderFt;
  if (fromBeadFt <= sidewallFt) return mapLinear(fromBeadFt, 0, sidewallFt, 0, RELIEF_SHOULDER_START);
  if (fromBeadFt <= crownFt) {
    return mapLinear(fromBeadFt, sidewallFt, crownFt, RELIEF_SHOULDER_START, RELIEF_CROWN_START);
  }
  return mapLinear(fromBeadFt, crownFt, middleFt, RELIEF_CROWN_START, 1);
}

/** Where each point of the section lands on the two textures, before going round the tire. */
function textureRows(section: TireSection): TextureRow[] {
  const distancesFt = distancesAlong(section.points);
  const acrossFt = Math.max(...distancesFt);
  const lettering = letteringBand(section);
  return distancesFt.map((distanceFt) => {
    const fromBeadFt = Math.min(distanceFt, acrossFt - distanceFt);
    // Both sidewalls are read from outside, so the word runs opposite ways round the lathe.
    const readingDirection = distanceFt < acrossFt / 2 ? 1 : -1;
    return {
      letteringPerRad: lettering ? readingDirection / lettering.arcRad : 0,
      letteringV: lettering ? 0.5 + (fromBeadFt - lettering.centreFt) / lettering.heightFt : OFF_THE_LETTERING,
      reliefV: reliefHeight(fromBeadFt, acrossFt / 2, section),
    };
  });
}

function layTextures(tire: THREE.BufferGeometry, section: TireSection): void {
  const rows = textureRows(section);
  const treadRadiusFt = Math.max(...section.points.map((point) => point.x));
  const treadRepeats = Math.round((2 * Math.PI * treadRadiusFt) / TREAD_REPEAT_FT);

  const letteringUvs: number[] = [];
  const reliefUvs: number[] = [];
  for (const centreRad of LETTERING_CENTRES_RAD) {
    for (let segment = 0; segment <= HALF_TURN_SEGMENTS; segment++) {
      const fromCentreRad = Math.PI * (segment / HALF_TURN_SEGMENTS - 0.5);
      const reliefU = (treadRepeats * (centreRad + fromCentreRad)) / (2 * Math.PI);
      for (const { letteringPerRad, letteringV, reliefV } of rows) {
        letteringUvs.push(0.5 + letteringPerRad * fromCentreRad, letteringV);
        reliefUvs.push(reliefU, reliefV);
      }
    }
  }
  tire.setAttribute("uv", new THREE.Float32BufferAttribute(letteringUvs, 2));
  tire.setAttribute("uv1", new THREE.Float32BufferAttribute(reliefUvs, 2));
}

/** Two halves rather than one turn, so each copy of the lettering starts and ends on a real edge. */
export function revolveTire(section: TireSection): THREE.BufferGeometry {
  const halves = LETTERING_CENTRES_RAD.map(
    (centreRad) => new THREE.LatheGeometry(section.points, HALF_TURN_SEGMENTS, centreRad - Math.PI / 2, Math.PI),
  );
  const tire = mergeGeometries(halves);
  layTextures(tire, section);
  return tire;
}
