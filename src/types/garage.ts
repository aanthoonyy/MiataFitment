import type { CarAppearance } from "@/types/appearance";
import type { SuspensionArms } from "@/types/suspension";

export type SavedConfigPayload = {
  version?: number;
  appearance?: CarAppearance;
  arms?: SuspensionArms;
  model?: string;
  wheelDesign?: string;
  settings?: Readonly<Record<string, number | undefined>>;
};

export type SavedConfig = {
  id: string;
  name: string;
  updatedAt: string;
  /** As stored, by any version of the app. readFitmentConfig makes sense of it. */
  payload?: unknown;
};

export type GarageProps = {
  /** Null shows the garage saved in this browser only. */
  userId: string | null;
};
