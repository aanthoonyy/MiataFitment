import type { BODY_SLOTS } from "@/constants/bodyParts";
import type { CarModel } from "@/types/car";

export type BodySlot = (typeof BODY_SLOTS)[number];

export type BodyParts = Record<BodySlot, string>;

export interface BodyPart {
  value: string;
  label: string;
  model: string | null;
  fits?: readonly CarModel[];
  /** A flare that is wider than the stock arch: the metal under it is cut away. */
  needsCutArch?: boolean;
  /** Shown instead of this front fender's own arch once that arch is cut. */
  cutArchModel?: string;
}
