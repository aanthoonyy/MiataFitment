import * as THREE from "three";
import { sidewallHalfWidthAt } from "./carcass";
import type { TireSection, TreadChain } from "@/types/tire";
// Everything upstream is worked in inches; the scene is in feet. Divided across
// the whole point rather than converted per axis.
import { RIM_FLANGE_HEIGHT_IN } from "@/constants/rimFlange";
import { INCHES_PER_FOOT, inchesToFeet } from "@/utils/unitConversions";

// --- turning the solved section into lathe points -------------------------

const SIDEWALL_SEGMENTS = 14;
const SHOULDER_SEGMENTS = 8;
const CROWN_SEGMENTS = 5;

// Tucks the sidewall's edge just inside the flange, so no gap opens between them.
const FLANGE_OVERLAP_IN = 0.05;
// Never let the flange swallow a very low profile tire's whole sidewall.
const MAX_FLANGE_COVER = 0.5;

// An arc swept about `centre`, with the angle measured off the tread centreline
// and opening out towards the shoulder -- so angle 0 is the crown and larger
// angles walk down the outboard side. Both endpoints are included.
function arcPoints(
  centre: THREE.Vector2,
  radius: number,
  [fromAngle, toAngle]: readonly [number, number],
  segments: number,
): THREE.Vector2[] {
  const points: THREE.Vector2[] = [];
  for (let i = 0; i <= segments; i++) {
    const angle = fromAngle + ((toAngle - fromAngle) * i) / segments;
    points.push(new THREE.Vector2(centre.x + radius * Math.cos(angle), centre.y - radius * Math.sin(angle)));
  }
  return points;
}

// How far up the sidewall the rim flange hides it, as a fraction of its height. Drawn any
// lower, the bead shows through the wheel's lip from inside.
function flangeCoverHeight(chain: TreadChain): number {
  return Math.min(
    (RIM_FLANGE_HEIGHT_IN - FLANGE_OVERLAP_IN) / chain.sidewallSpan,
    chain.handoverHeight * MAX_FLANGE_COVER,
  );
}

// The bead stays exactly on the rim at exactly the rim's width whatever the
// carcass does, so the tire still seats on the wheel.
function sidewallPoints(chain: TreadChain, rimRadius: number): THREE.Vector2[] {
  const coveredHeight = flangeCoverHeight(chain);
  const points: THREE.Vector2[] = [];
  for (let i = 0; i <= SIDEWALL_SEGMENTS; i++) {
    const h = THREE.MathUtils.lerp(coveredHeight, chain.handoverHeight, i / SIDEWALL_SEGMENTS);
    points.push(new THREE.Vector2(rimRadius + h * chain.sidewallSpan, -sidewallHalfWidthAt(h, chain.aimedCarcass)));
  }
  return points;
}

/** Distance along the rubber from the first point to each of them. */
export function distancesAlong(points: THREE.Vector2[]): number[] {
  let distance = 0;
  let previous = points[0];
  return points.map((point) => {
    distance += previous ? point.distanceTo(previous) : 0;
    previous = point;
    return distance;
  });
}

const lengthOf = (points: THREE.Vector2[]) => Math.max(...distancesAlong(points));

// Half the cross section, from the outboard bead round to the centre of the
// tread, in its three runs. Each starts on the point the one before ended on.
function halfProfile(chain: TreadChain, rimRadius: number) {
  return {
    sidewall: sidewallPoints(chain, rimRadius),
    shoulder: arcPoints(
      chain.shoulderCentre,
      chain.shoulderRadius,
      [Math.PI / 2 - chain.joinAngle, chain.crownAngle],
      SHOULDER_SEGMENTS,
    ),
    crown: arcPoints(chain.crownCentre, chain.crownRadius, [chain.crownAngle, 0], CROWN_SEGMENTS),
  };
}

// The full section for the lathe: half of it mirrored about the tread centre
// back out to the far bead, then converted to the scene's units. The points the
// runs share are dropped as they are joined.
export function tireSection(chain: TreadChain, rimRadius: number): TireSection {
  const { sidewall, shoulder, crown } = halfProfile(chain, rimRadius);
  const half = [...sidewall, ...shoulder.slice(1), ...crown.slice(1)];
  const mirrored = half
    .slice(0, -1)
    .reverse()
    .map((point) => new THREE.Vector2(point.x, -point.y));
  return {
    points: [...half, ...mirrored].map((point) => point.clone().divideScalar(INCHES_PER_FOOT)),
    sidewallFt: inchesToFeet(lengthOf(sidewall)),
    shoulderFt: inchesToFeet(lengthOf(shoulder)),
  };
}
