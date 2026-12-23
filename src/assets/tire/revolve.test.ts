import type * as THREE from "three";
import { describe, expect, it } from "vitest";

import { feetToInches } from "@/utils/unitConversions";
import { mountCarcass } from "./carcass";
import { tireSection } from "./profile";
import { letteringBand, revolveTire } from "./revolve";
import { solveTreadChain } from "./treadChain";

function sectionOf(widthMm: number, sidewallIn: number, rimDiameterIn: number, rimWidthIn: number) {
  const aspectRatio = (sidewallIn * 2540) / widthMm;
  const rimRadiusIn = rimDiameterIn / 2;
  const carcass = mountCarcass(widthMm, aspectRatio, rimWidthIn);
  return tireSection(solveTreadChain(carcass, rimRadiusIn, rimRadiusIn + sidewallIn), rimRadiusIn);
}

const stock = sectionOf(185, 4.37, 14, 6);

describe("letteringBand", () => {
  it.each([
    ["stock", stock],
    ["tall", sectionOf(185, 5.1, 13, 5)],
    ["low", sectionOf(215, 2.96, 18, 8)],
    ["stretched", sectionOf(165, 3.25, 15, 9)],
  ])("keeps the lettering on a %s sidewall", (_, section) => {
    const band = letteringBand(section);
    expect(band).not.toBeNull();
    if (!band) return;
    expect(band.centreFt - band.heightFt / 2).toBeGreaterThan(0);
    expect(band.centreFt + band.heightFt / 2).toBeLessThan(section.sidewallFt);
  });

  it("goes without on a sidewall too thin to read it on", () => {
    expect(letteringBand(sectionOf(165, 0.9, 18, 9))).toBeNull();
  });
});

describe("revolveTire", () => {
  const tire = revolveTire(stock);
  const position = tire.getAttribute("position");
  const lettering = tire.getAttribute("uv");

  // Turned onto its axle, the lathe's -z is up, +x is the tail, and +y is the left of the car.
  function letteringNear(point: { x: number; y: number }): THREE.Vector2Like[] {
    const found = [];
    for (let i = 0; i < position.count; i++) {
      const isAtTop = position.getZ(i) < 0;
      // A little clear of the middle, where rounding decides which side a point is on.
      const isAlong = position.getX(i) * point.x > 0.01 && Math.sign(position.getY(i)) === point.y;
      const [u, v] = [lettering.getX(i), lettering.getY(i)];
      if (isAtTop && isAlong && v > 0 && v < 1 && u > 0 && u < 1) found.push({ x: u, y: v });
    }
    return found;
  }

  it("keeps the outside of the tire at the size asked for", () => {
    tire.computeBoundingBox();
    expect(feetToInches(tire.boundingBox?.max.x ?? 0)).toBeCloseTo(7 + 4.37, 4);
  });

  it("reads forwards from both sides of the car", () => {
    const [nose, tail, leftSide, rightSide] = [-1, 1, 1, -1];
    const startsAt = (along: number, side: number) => letteringNear({ x: along, y: side }).every(({ x }) => x < 0.5);
    expect(letteringNear({ x: nose, y: leftSide }).length).toBeGreaterThan(0);
    // Seen from the left the nose is on the reader's left, and from the right it is on their right.
    expect(startsAt(nose, leftSide)).toBe(true);
    expect(startsAt(tail, leftSide)).toBe(false);
    expect(startsAt(tail, rightSide)).toBe(true);
    expect(startsAt(nose, rightSide)).toBe(false);
  });
});
