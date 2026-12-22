import { create } from "zustand";
import {
  createGarageConfig,
  listGarageConfigs,
  deleteGarageConfig,
  updateGarageConfig,
} from "@/services/garageAPI";
import {
  createLocalConfig,
  deleteLocalConfig,
  listLocalConfigs,
  updateLocalConfig,
} from "@/services/localGarage";
import { STRINGS } from "@/i18n/strings";
import type { GarageStore } from "@/types/stores";
import { useUIStore } from "./uiStore";

// Short enough to allow a terse name, long enough that a stray keystroke is
// not saved as a config.
export const MIN_CONFIG_NAME_LENGTH = 2;

// Free tier allowance, overridable per mount.
export const DEFAULT_MAX_SAVES = 5;


// Selectors rather than derived values in the component, so a change to an
// unrelated part of the store does not re-render every consumer.
export const selectIsAtLimit = (state: GarageStore) =>
  state.configs.length >= state.maxSaves;

export const selectCanSaveName = (state: GarageStore) =>
  state.saveName.trim().length >= MIN_CONFIG_NAME_LENGTH;

export const selectNameTaken = (state: GarageStore) =>
  state.configs.some(
    (c) => c.name.toLowerCase() === state.saveName.trim().toLowerCase()
  );

export const selectSaveHelperText = (state: GarageStore) => {
  const nameTaken = selectNameTaken(state);
  const isAtLimit = selectIsAtLimit(state);

  if (nameTaken)
    return "A config with this name already exists — overwrite it?";
  if (isAtLimit)
    return `You've hit the ${state.maxSaves}-save limit. Delete one to save a new config.`;
  return "Tip: include wheel/tire/alignment in the name.";
};

function reportFailure(message: string, cause: unknown) {
  console.error(message, cause);
  useUIStore.getState().setNotice({ message });
}

// Only the newest load may fill the garage, so one that finishes after signing
// in or out cannot show somebody else's builds.
let latestLoad = 0;

export const useGarageStore = create<GarageStore>((set, get) => ({
  configs: [],
  saveName: "",
  saveDialogOpen: false,
  loading: false,
  saving: false,
  maxSaves: DEFAULT_MAX_SAVES,
  // Whose garage is showing; null is the signed-out, this-browser-only garage.
  userId: null,

  setSaveName: (name) => set({ saveName: name }),
  setSaveDialogOpen: (open) => set({ saveDialogOpen: open }),
  setMaxSaves: (max) => set({ maxSaves: max }),

  fetchConfigs: async (userId) => {
    const load = ++latestLoad;
    const isSameGarage = get().userId === userId;
    set({ loading: true, userId, configs: isSameGarage ? get().configs : [] });
    try {
      const rows = userId ? await listGarageConfigs(userId) : await listLocalConfigs();
      if (load === latestLoad) set({ configs: rows });
    } catch (e) {
      if (load === latestLoad) reportFailure(STRINGS.notices.garageLoadFailed, e);
    } finally {
      if (load === latestLoad) set({ loading: false });
    }
  },

  saveConfig: async (userId, name, payload) => {
    const state = get();
    const trimmedName = name.trim();

    if (!trimmedName || trimmedName.length < MIN_CONFIG_NAME_LENGTH) return;
    if (selectNameTaken(state)) return;
    if (selectIsAtLimit(state)) return;
    if (state.saving) return;

    set({ saving: true });
    try {
      const saved = userId
        ? await createGarageConfig({ userId, name: trimmedName, payload })
        : await createLocalConfig({ name: trimmedName, payload });
      if (get().userId !== userId) return;

      set((s) => ({
        configs: [{ ...saved, payload }, ...s.configs],
      }));

      get().resetSaveDialog();
    } catch (e) {
      reportFailure(STRINGS.notices.garageSaveFailed, e);
    } finally {
      set({ saving: false });
    }
  },

  overwriteConfig: async (configId, payload) => {
    if (!configId) return;

    try {
      const updated = get().userId
        ? await updateGarageConfig({ id: configId, payload })
        : await updateLocalConfig({ id: configId, payload });

      set((s) => ({
        configs: s.configs.map((c) =>
          c.id === configId ? { ...c, ...updated, payload } : c
        ),
      }));

      get().resetSaveDialog();
    } catch (e) {
      reportFailure(STRINGS.notices.garageSaveFailed, e);
    }
  },

  deleteConfig: async (configId) => {
    try {
      await (get().userId ? deleteGarageConfig(configId) : deleteLocalConfig(configId));
      set((state) => ({
        configs: state.configs.filter((c) => c.id !== configId),
      }));
    } catch (e) {
      reportFailure(STRINGS.notices.garageDeleteFailed, e);
    }
  },

  resetSaveDialog: () => {
    set({ saveName: "", saveDialogOpen: false });
  },
}));
