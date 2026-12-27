import { useFitmentStore } from "@/stores/fitmentStore";
import { useUIStore } from "@/stores/uiStore";

/** Swaps the build on screen for another, leaving a notice that can put it back. */
export function replaceBuild(message: string, replace: () => void) {
  const { model, settings, appearance, wheelDesign, matchWheels, matchTires } = useFitmentStore.getState();
  const previousBuild = { model, settings, appearance, wheelDesign, matchWheels, matchTires };

  replace();
  useUIStore.getState().setNotice({ message, undo: () => useFitmentStore.setState(previousBuild) });
}
