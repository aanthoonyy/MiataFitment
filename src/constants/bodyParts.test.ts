import { describe, expect, it } from "vitest";
import {
  BODY_SLOTS,
  bodyPartModelPath,
  bodyPartsFor,
  cutArchModelPath,
  resolveBodyPart,
  resolveBodyParts,
  shellModelPath,
  slotsWithChoices,
} from "@/constants/bodyParts";
import { AXLES } from "@/constants/wheelPositions";
import type { BodyParts } from "@/types/bodyParts";

describe("NB body parts", () => {
  it("offers the NA's mirrors", () => {
    expect(slotsWithChoices("nb")).toContain("mirrors");
    const values = (model: "na" | "nb") => bodyPartsFor(model, "mirrors").map((part) => part.value);
    expect(values("nb")).toEqual(values("na"));
  });

  it("loads its own files", () => {
    expect(bodyPartModelPath("nb", "mirrors", "m2-1028")).toBe("/body/nb/mirrors/m2-1028.glb");
    expect(bodyPartModelPath("nb", "bumperFront", "stock")).toBe("/body/nb/bumper-front/stock.glb");
    expect(bodyPartModelPath("nb", "fendersFront", "stock")).toBeNull();
  });

  it("falls back to stock for parts that only fit the NA", () => {
    expect(resolveBodyPart("nb", "bumperFront", "racing-beat")).toBe("stock");
  });
});

describe("NB2 body parts", () => {
  it("has its own front bumper on the NB1's shell", () => {
    expect(shellModelPath("nb2")).toBe(shellModelPath("nb"));
    expect(bodyPartModelPath("nb2", "bumperFront", "stock")).toBe("/body/nb2/bumper-front/stock.glb");
    expect(bodyPartModelPath("nb", "bumperFront", "stock")).toBe("/body/nb/bumper-front/stock.glb");
  });

  it("shares the NB1's other panels and mirrors", () => {
    for (const slot of ["skirts", "bumperRear", "roof", "mirrors"] as const) {
      expect(bodyPartModelPath("nb2", slot, "stock")).toBe(bodyPartModelPath("nb", slot, "stock"));
    }
    expect(bodyPartsFor("nb2", "mirrors")).toEqual(bodyPartsFor("nb", "mirrors"));
  });

  it("offers the NB1's rears, skirts and wings, but not its fronts", () => {
    for (const slot of ["bumperRear", "skirts", "wing"] as const) {
      expect(bodyPartsFor("nb2", slot)).toEqual(expect.arrayContaining([...bodyPartsFor("nb", slot)]));
    }
    expect(bodyPartsFor("nb2", "bumperFront").map((part) => part.model)).not.toContain(
      "/body/nb/bumper-front/charge-speed.glb",
    );
  });

  it("offers one stock part in every slot", () => {
    for (const slot of BODY_SLOTS) {
      expect(bodyPartsFor("nb2", slot).filter((part) => part.value === "stock")).toHaveLength(1);
    }
  });
});

describe("NA cut arches", () => {
  it("leaves the stock arches alone without flares", () => {
    const paths = AXLES.map((axle) => cutArchModelPath("na", axle, resolveBodyParts("na", {})));

    expect(paths).toEqual([null, null]);
  });

  it("cuts only the arch whose flare asks for it", () => {
    const paths = AXLES.map((axle) => cutArchModelPath("na", axle, resolveBodyParts("na", { flaresRear: "n2" })));

    expect(paths).toEqual([null, "/body/na/arches/rear-cut.glb"]);
  });

  it("keeps unreleased flares off saved builds", () => {
    expect(resolveBodyParts("na", { flaresFront: "ak" }).flaresFront).toBe("stock");
  });
});

describe("NB cut arches", () => {
  it("cuts the shared shell's arches on both NBs, and only under flares", () => {
    for (const model of ["nb", "nb2"] as const) {
      const cutBy = (parts: Partial<BodyParts>) =>
        AXLES.map((axle) => cutArchModelPath(model, axle, resolveBodyParts(model, parts)));

      expect(cutBy({})).toEqual([null, null]);
      expect(cutBy({ flaresFront: "carbonmiata", flaresRear: "carbonmiata" })).toEqual([
        "/body/nb/arches/front-cut.glb",
        "/body/nb/arches/rear-cut.glb",
      ]);
    }
  });
});
