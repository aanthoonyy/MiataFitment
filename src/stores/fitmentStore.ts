import { readCarAppearance } from "@/utils/carAppearance";
import { resolveBodyParts } from "@/constants/bodyParts";
import { create } from "zustand";
import { persist } from "zustand/middleware";
import { DEFAULT_SETTINGS } from "@/constants/defaultSettings";
import type { Settings } from "@/types/settings";

import { STOCK_ARMS } from "@/constants/suspensionArms";
import { DEFAULT_WHEEL_DESIGN } from "@/constants/wheelDesigns";
import type { FitmentConfig, FitmentStore } from "@/types/stores";
import { followRideHeight } from "@/utils/camberFollow";
import { readFitmentConfig } from "@/utils/fitmentConfig";
import type { CarModel } from "@/types/car";
import type { SettingPair } from "@/types/settings";

export type { CarModel };

// The front/rear pairs each match toggle keeps equal. A new paired setting has
// to be listed here too, or the toggle will quietly leave it unmatched.
const MATCHED_WHEEL_KEYS: readonly SettingPair[] = [
  ["frontWheelWidthIn", "rearWheelWidthIn"],
  ["frontWheelDiameterIn", "rearWheelDiameterIn"],
  ["frontWheelOffsetMm", "rearWheelOffsetMm"],
  ["frontWheelSpacerMm", "rearWheelSpacerMm"],
];

const MATCHED_TIRE_KEYS: readonly SettingPair[] = [
  ["frontTireWidthMm", "rearTireWidthMm"],
  ["frontTireAspectRatio", "rearTireAspectRatio"],
];

function mirrorToRear(settings: Settings, pairs: readonly SettingPair[]): Settings {
  const mirrored = { ...settings };
  for (const [front, rear] of pairs) mirrored[rear] = settings[front];
  return mirrored;
}

const isMatched = (settings: Settings, pairs: readonly SettingPair[]) =>
  pairs.every(([front, rear]) => settings[front] === settings[rear]);

// Applied on every write rather than from an effect watching the front values,
// so the rear can never be briefly out of step with the front.
function applyMatching(settings: Settings, matchWheels: boolean, matchTires: boolean): Settings {
  let matched = settings;
  if (matchWheels) matched = mirrorToRear(matched, MATCHED_WHEEL_KEYS);
  if (matchTires) matched = mirrorToRear(matched, MATCHED_TIRE_KEYS);
  return matched;
}

/** Everything a share link or saved build carries, read when it is needed. */
export function currentFitment(): FitmentConfig {
  const { model, settings, appearance, arms, wheelDesign } = useFitmentStore.getState();
  return { model, settings, appearance, arms, wheelDesign };
}

export const useFitmentStore = create<FitmentStore>()(
  persist(
    (set) => ({
      model: "na",
      appearance: readCarAppearance("na", undefined),
      settings: DEFAULT_SETTINGS,
      arms: STOCK_ARMS,
      wheelDesign: DEFAULT_WHEEL_DESIGN,
      matchWheels: false,
      matchTires: false,
      partsByModel: {},

      setModel: (model) =>
        set((state) => ({
          model,
          partsByModel: { ...state.partsByModel, [state.model]: state.appearance.parts },
          appearance: readCarAppearance(model, {
            ...state.appearance,
            parts: state.partsByModel[model] ?? state.appearance.parts,
          }),
          settings: followRideHeight(state, { model, settings: state.settings }),
        })),
      setArms: (axle, choice) => set((state) => ({ arms: { ...state.arms, [axle]: choice } })),
      setBodyPart: (slot, value) =>
        set((state) => ({
          appearance: {
            ...state.appearance,
            parts: resolveBodyParts(state.model, state.appearance.parts, { slot, value }),
          },
        })),
      setCarColor: (hex) =>
        set((state) => ({
          appearance: readCarAppearance(state.model, {
            ...state.appearance,
            paint: { ...state.appearance.paint, hex },
          }),
        })),
      setCarMetallic: (metallic) =>
        set((state) => ({
          appearance: { ...state.appearance, paint: { ...state.appearance.paint, metallic } },
        })),

      setWheelPartFinish: (part, patch) =>
        set((state) => ({
          appearance: {
            ...state.appearance,
            wheels: { ...state.appearance.wheels, [part]: { ...state.appearance.wheels[part], ...patch } },
          },
        })),

      setWheelDesign: (design) => set({ wheelDesign: design }),

      updateSettings: (patch) =>
        set((state) => ({
          settings: applyMatching(
            followRideHeight(state, { model: state.model, settings: { ...state.settings, ...patch } }),
            state.matchWheels,
            state.matchTires,
          ),
        })),

      resetSettings: () => set({ settings: DEFAULT_SETTINGS, arms: STOCK_ARMS }),

      loadConfig: (config) =>
        set((state) => ({
          model: config.model,
          appearance: readCarAppearance(config.model, config.appearance),
          settings: config.settings,
          arms: config.arms,
          wheelDesign: config.wheelDesign ?? state.wheelDesign,
          // A staggered build unticks "match front" rather than being flattened by it.
          matchWheels: state.matchWheels && isMatched(config.settings, MATCHED_WHEEL_KEYS),
          matchTires: state.matchTires && isMatched(config.settings, MATCHED_TIRE_KEYS),
        })),

      setMatchWheels: (match) =>
        set((state) => ({
          matchWheels: match,
          settings: match ? mirrorToRear(state.settings, MATCHED_WHEEL_KEYS) : state.settings,
        })),

      setMatchTires: (match) =>
        set((state) => ({
          matchTires: match,
          settings: match ? mirrorToRear(state.settings, MATCHED_TIRE_KEYS) : state.settings,
        })),
    }),
    {
      name: "fitment-storage",
      merge: (persistedState, currentState) => {
        if (!persistedState || typeof persistedState !== "object" || Array.isArray(persistedState)) {
          return currentState;
        }
        const persisted = persistedState as Record<string, unknown>;
        const config = readFitmentConfig(persisted);
        const matchWheels =
          typeof persisted.matchWheels === "boolean" ? persisted.matchWheels : currentState.matchWheels;
        const matchTires = typeof persisted.matchTires === "boolean" ? persisted.matchTires : currentState.matchTires;

        return {
          ...currentState,
          ...config,
          wheelDesign: config.wheelDesign ?? currentState.wheelDesign,
          matchWheels,
          matchTires,
          settings: applyMatching(config.settings, matchWheels, matchTires),
        };
      },
    },
  ),
);
