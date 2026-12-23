import { ARM_SPECS } from "@/constants/suspensionArms";
import type { Axle } from "@/types/car";
import type { ArmChoice, SuspensionArms } from "@/types/suspension";

export function readArmChoice(axle: Axle, input: unknown): ArmChoice {
  return ARM_SPECS[axle].find(({ choice }) => choice === input)?.choice ?? "stock";
}

/** Builds saved before there were arms to pick come back on stock ones. */
export function readSuspensionArms(input: unknown): SuspensionArms {
  const saved = input !== null && typeof input === "object" ? (input as Partial<Record<Axle, unknown>>) : {};
  return { front: readArmChoice("front", saved.front), rear: readArmChoice("rear", saved.rear) };
}
