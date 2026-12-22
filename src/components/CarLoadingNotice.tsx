import { STRINGS } from "@/i18n/strings";
import { useUIStore } from "@/stores";

/** Covers the first load, when the wheels are drawn before there is a car above them. */
export function CarLoadingNotice() {
  const { phase, hasBody } = useUIStore((state) => state.bodyLoadStatus);
  if (phase !== "loading" || hasBody) return null;

  return (
    <div role="status" className="pointer-events-none fixed inset-x-3 top-20 z-[50] flex justify-center">
      <div className="aero-glass flex items-center gap-2.5 rounded-full px-4 py-2 text-sm font-semibold text-ink">
        <span className="h-4 w-4 animate-spin rounded-full border-2 border-brand/30 border-t-brand" />
        {STRINGS.visualizer.loadingCar}
      </div>
    </div>
  );
}
