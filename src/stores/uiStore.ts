import { create } from "zustand";
import type { UIStore } from "@/types/stores";

export const useUIStore = create<UIStore>((set) => ({
  bodyLoadStatus: { phase: "idle", hasBody: false },
  bodyRetryRequest: 0,
  setBodyLoadStatus: (status) => set({ bodyLoadStatus: status }),
  retryBody: () => set((state) => ({ bodyRetryRequest: state.bodyRetryRequest + 1 })),
  isSettingsOpen: typeof window !== "undefined" && window.innerWidth >= 1024,
  isSupportOpen: false,
  focusedPart: null,
  activeTab: "alignment",
  bounceRequested: false,
  showGround: false,
  rake: null,

  setSettingsOpen: (open) => set({ isSettingsOpen: open }),
  toggleSettings: () => set((state) => ({ isSettingsOpen: !state.isSettingsOpen })),
  setSupportOpen: (open) => set({ isSupportOpen: open }),
  setFocusedPart: (part) => set({ focusedPart: part }),
  setActiveTab: (tab) => set({ activeTab: tab }),
  requestBounce: () => set({ bounceRequested: true }),
  clearBounceRequest: () => set({ bounceRequested: false }),
  setShowGround: (show) => set({ showGround: show }),
  setRake: (rake) => set({ rake }),
}));
