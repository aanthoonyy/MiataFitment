import { create } from "zustand";
import { persist } from "zustand/middleware";
import { getUserSettings, saveUserSettings } from "@/services/userSettingsAPI";
import type { UserSettingsStore } from "@/types/stores";

// Counts loads and changes, so a slow load cannot undo a newer choice.
let latestRequest = 0;

export const useUserSettingsStore = create<UserSettingsStore>()(
  persist(
    (set, get) => ({
      metric: false,
      loading: false,
      saving: false,
      error: null,

      fetchSettings: async (userId) => {
        if (!userId) return;

        const request = ++latestRequest;
        set({ loading: true, error: null });

        try {
          const row = await getUserSettings(userId);
          if (row && request === latestRequest) {
            set({ metric: row.metric });
          }
        } catch (e) {
          set({ error: e });
          console.error("Failed to load user settings", e);
        } finally {
          set({ loading: false });
        }
      },

      setMetric: async (value, userId) => {
        const request = ++latestRequest;
        const prev = get().metric;
        set({ metric: value });

        if (!userId) return;

        set({ saving: true, error: null });

        try {
          await saveUserSettings({ userId, metric: value });
        } catch (e) {
          set(request === latestRequest ? { metric: prev, error: e } : { error: e });
          console.error("Failed to save user settings", e);
        } finally {
          set({ saving: false });
        }
      },

      toggleMetric: async (userId) => {
        const { metric, setMetric } = get();
        return setMetric(!metric, userId);
      },
    }),
    {
      name: "user-settings-storage",
      partialize: (state) => ({
        metric: state.metric,
      }),
    },
  ),
);
