import { STRINGS, t } from "@/i18n/strings";
import { useUIStore } from "@/stores";
import { useUserSettingsStore } from "@/stores/userSettingsStore";
import type { Rake } from "@/types/rake";
import { inchesToMm } from "@/utils/unitConversions";

// Below this the axles are as good as level; tire rounding alone gets close.
const LEVEL_TOLERANCE_IN = 0.05;
const DEGREE_DECIMALS = 2;
const INCH_DECIMALS = 2;
const MM_DECIMALS = 0;

// Rides along with the ground grid: the grid shows the tilt, this puts a number on it.
export function RakeReadout() {
  const showGround = useUIStore((state) => state.showGround);
  const rake = useUIStore((state) => state.rake);
  const isMetric = useUserSettingsStore((state) => state.metric);
  if (!showGround || !rake) return null;

  return (
    <div className="aero-glass pointer-events-none absolute left-4 top-20 z-[50] rounded-2xl px-3 py-2 text-ink">
      <div className="text-[11px] font-semibold uppercase tracking-wide text-ink/60">
        {STRINGS.account.rakeLabel}
      </div>
      <div className="text-sm font-semibold tabular-nums">{describeRake(rake, isMetric)}</div>
    </div>
  );
}

function describeRake(rake: Rake, isMetric: boolean): string {
  const dropIn = Math.abs(rake.noseDropIn);
  if (dropIn < LEVEL_TOLERANCE_IN) return STRINGS.account.rakeLevel;

  const angle = t(STRINGS.units.degreeValue, { value: Math.abs(rake.angleDeg).toFixed(DEGREE_DECIMALS) });
  const drop = isMetric
    ? t(STRINGS.units.millimetreValue, { value: inchesToMm(dropIn).toFixed(MM_DECIMALS) })
    : t(STRINGS.units.inchValue, { value: dropIn.toFixed(INCH_DECIMALS) });
  const direction = rake.noseDropIn > 0 ? STRINGS.account.rakeNoseDown : STRINGS.account.rakeNoseUp;
  return `${angle} · ${drop} ${direction}`;
}
