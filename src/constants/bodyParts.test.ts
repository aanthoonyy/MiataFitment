import { existsSync } from "node:fs";
import { describe, expect, it } from "vitest";
import {
  BODY_SLOTS,
  bodyPartModelPath,
  bodyPartPicturePath,
  bodyPartsFor,
  cutArchModelPath,
  resolveBodyPart,
  resolveBodyParts,
  shellModelPath,
  slotsWithChoices,
} from "@/constants/bodyParts";
import { AXLES } from "@/constants/wheelPositions";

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

describe("wide flares", () => {
  // Built and defined, but not released yet. Releasing one should bring back a test of its cut arch.
  it("stay hidden, off saved builds and off the stock arches", () => {
    const saved = [
      ["na", "n2"],
      ["na", "pandem-v1"],
      ["nb", "carbonmiata"],
      ["nb2", "carbonmiata"],
    ] as const;
    for (const [model, flares] of saved) {
      const parts = resolveBodyParts(model, { flaresFront: flares, flaresRear: flares });

      expect([parts.flaresFront, parts.flaresRear]).toEqual(["stock", "stock"]);
      expect(AXLES.map((axle) => cutArchModelPath(model, axle, parts))).toEqual([null, null]);
      expect(slotsWithChoices(model)).not.toContain("flaresFront");
    }
  });
});

describe("picker pictures", () => {
  // A missing one means scripts/render-body-thumbnails.py has not been run for a new part.
  it("exist for every part on offer", () => {
    const pictures = (["na", "nb", "nb2", "nd"] as const).flatMap((model) =>
      slotsWithChoices(model).flatMap((slot) =>
        bodyPartsFor(model, slot).map((part) => bodyPartPicturePath(model, slot, part)),
      ),
    );

    expect(pictures.filter((path) => !existsSync(`public${path}`))).toEqual([]);
  });
});

describe("ND", () => {
  it("has a file for its shell and each stock panel", () => {
    const panels = (["bumperFront", "bumperRear", "skirts", "roof", "mirrors"] as const).map((slot) =>
      bodyPartModelPath("nd", slot, "stock"),
    );

    expect([shellModelPath("nd"), ...panels].filter((path) => !path || !existsSync(`public${path}`))).toEqual([]);
  });

  it("has a file for every part on offer, and offers none to the other cars", () => {
    const offered = slotsWithChoices("nd").flatMap((slot) =>
      bodyPartsFor("nd", slot).filter((part) => part.value !== "stock"),
    );

    expect(slotsWithChoices("nd")).toEqual(expect.arrayContaining(["bumperFront", "bumperRear", "skirts", "wing"]));
    expect(offered.filter(({ model }) => !model?.startsWith("/body/nd/") || !existsSync(`public${model}`))).toEqual([]);
    expect(resolveBodyPart("na", "bumperFront", "ms-aero")).toBe("stock");
  });
});
