import { create } from "zustand";
import { persist } from "zustand/middleware";
import { getUserSettings, saveUserSettings } from "@/services/userSettingsAPI";
import type { UserSettingsStore } from "@/types/stores";


export const useUserSettingsStore = create<UserSettingsStore>()(
  persist(
    (set, get) => ({
      metric: false,
      loading: false,
      saving: false,
      error: null,

      fetchSettings: async (userId) => {
        if (!userId) return;

        set({ loading: true, error: null });

        try {
          const row = await getUserSettings(userId);
          if (row) {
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
        const prev = get().metric;
        set({ metric: value });

        if (!userId) return;

        set({ saving: true, error: null });

        try {
          await saveUserSettings({ userId, metric: value });
        } catch (e) {
          set({ metric: prev, error: e });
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
    }
  )
);
