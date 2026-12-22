import type { BODY_SLOTS } from "@/constants/bodyParts";
import type { CarModel } from "@/types/car";

export type BodySlot = (typeof BODY_SLOTS)[number];

export type BodyParts = Record<BodySlot, string>;

export interface BodyPart {
  value: string;
  label: string;
  model: string | null;
  fits?: readonly CarModel[];
}
