import { create } from "zustand";
import type { UIStore } from "@/types/stores";

export const useUIStore = create<UIStore>((set) => ({
  notice: null,
  setNotice: (notice) => set({ notice }),
  bodyLoadStatus: { phase: "idle", hasBody: false },
  bodyRetryRequest: 0,
  setBodyLoadStatus: (status) => set({ bodyLoadStatus: status }),
  retryBody: () => set((state) => ({ bodyRetryRequest: state.bodyRetryRequest + 1 })),
  isSettingsOpen: typeof window !== "undefined" && window.innerWidth >= 1024,
  isSupportOpen: false,
  focusedPart: null,
  activeTab: "alignment",
  bounceRequested: false,
  showRake: false,
  showGround: true,
  showBubbles: true,
  rake: null,

  setSettingsOpen: (open) => set({ isSettingsOpen: open }),
  toggleSettings: () => set((state) => ({ isSettingsOpen: !state.isSettingsOpen })),
  setSupportOpen: (open) => set({ isSupportOpen: open }),
  setFocusedPart: (part) => set({ focusedPart: part }),
  setActiveTab: (tab) => set({ activeTab: tab }),
  requestBounce: () => set({ bounceRequested: true }),
  clearBounceRequest: () => set({ bounceRequested: false }),
  setShowRake: (show) => set({ showRake: show }),
  setShowGround: (show) => set({ showGround: show }),
  setShowBubbles: (show) => set({ showBubbles: show }),
  setRake: (rake) => set({ rake }),
}));
