import { describe, expect, it } from "vitest";
import { bodyPartModelPath, bodyPartsFor, resolveBodyPart, slotsWithChoices } from "@/constants/bodyParts";

describe("NB body parts", () => {
  it("offers the NA's mirrors and nothing else", () => {
    expect(slotsWithChoices("nb")).toEqual(["mirrors"]);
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
