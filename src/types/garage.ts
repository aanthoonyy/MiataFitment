import type { CarAppearance } from "@/utils/carAppearance";

export type SavedConfigPayload = {
      version?: number;
      appearance?: CarAppearance;
      model?: string;
      wheelDesign?: string;
      settings?: Readonly<Record<string, number | undefined>>;
};

export type SavedConfig = {
  id: string;
  name: string;
  updatedAt: string;
  payload?: SavedConfigPayload;
};

export type GarageProps = {
  /** Null shows the garage saved in this browser only. */
  userId: string | null;
  maxSaves?: number;
};
