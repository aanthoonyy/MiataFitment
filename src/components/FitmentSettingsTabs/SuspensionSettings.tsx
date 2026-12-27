import { SettingsCard } from "@/components/ui/settings-card";
import { useSetting } from "@/hooks/useSetting";
import { inchesToMm, radiansToDegrees } from "@/utils/unitConversions";
import { useFitmentStore } from "@/stores";
import { useUserSettingsStore } from "@/stores/userSettingsStore";
import { ALIGNMENT_KEYS } from "@/constants/alignmentKeys";

import { STRINGS, t } from "@/i18n/strings";
import {
  CASTER_RANGE,
  RIDE_HEIGHT_RANGE,
  STANDARD_CAMBER_RANGE,
  STOCK_RIDE_HEIGHT,
  TOE_RANGE,
  hubToFenderAtRest,
} from "@/utils/suspensionGeometry";
import { snapToStep } from "@/utils/snapToStep";
import { withCamber } from "@/utils/camberSplit";
import { AdvancedSuspension } from "./AdvancedSuspension";
import { AlignmentSlider } from "./AlignmentSlider";
import type { SuspensionSettingsProps } from "@/types/props/settings";

// Matches what the readout used to show before the conversion moved out of a
// helper that rounded on your behalf.
const MM_DECIMALS = 2;
const INCH_DECIMALS = 2;

export function SuspensionSettings({ title, axle }: SuspensionSettingsProps) {
  const keys = ALIGNMENT_KEYS[axle];
  const model = useFitmentStore((state) => state.model);
  const [rideHeightFt, setRideHeight] = useSetting(keys.rideHeightFt);
  const camberDeg = useFitmentStore((state) => state.settings[keys.camberDeg]);
  const updateSettings = useFitmentStore((state) => state.updateSettings);
  const [toeRad, setToe] = useSetting(keys.toeRad);
  const [casterDeg, setCaster] = useSetting("frontCasterDeg");

  // Single source of truth — kept in sync with the Account tab's toggle.
  const isMetric = useUserSettingsStore((state) => state.metric);

  const formatLength = (inches: number) =>
    isMetric
      ? t(STRINGS.units.millimetreValue, {
          value: Number(inchesToMm(inches).toFixed(MM_DECIMALS)),
        })
      : t(STRINGS.units.inchValue, { value: inches.toFixed(INCH_DECIMALS) });

  const hubToFenderText = formatLength(hubToFenderAtRest(model, axle, rideHeightFt));
  const rideHeightText =
    rideHeightFt === STOCK_RIDE_HEIGHT
      ? t(STRINGS.alignment.stockValue, {
          value: hubToFenderText,
        })
      : hubToFenderText;

  return (
    <SettingsCard title={title}>
      <div className="space-y-4">
        <AlignmentSlider
          id={`${axle}-rideHeightFt`}
          label={STRINGS.alignment.rideHeight}
          valueText={rideHeightText}
          value={rideHeightFt}
          range={RIDE_HEIGHT_RANGE}
          onChange={setRideHeight}
        />

        <AlignmentSlider
          id={`${axle}-camberDeg`}
          label={STRINGS.alignment.camber}
          valueText={t(STRINGS.units.degreeValue, { value: camberDeg.toFixed(1) })}
          value={Math.max(camberDeg, STANDARD_CAMBER_RANGE.min)}
          range={STANDARD_CAMBER_RANGE}
          onChange={(next) => updateSettings(withCamber(useFitmentStore.getState(), axle, next))}
        />

        {axle === "front" ? (
          <AlignmentSlider
            id={`${axle}-casterDeg`}
            label={STRINGS.alignment.caster}
            valueText={t(STRINGS.units.degreeValue, { value: casterDeg.toFixed(1) })}
            value={casterDeg}
            range={CASTER_RANGE}
            onChange={(next) => setCaster(snapToStep(next, CASTER_RANGE.step))}
          />
        ) : null}

        <AlignmentSlider
          id={`${axle}-toeRad`}
          label={STRINGS.alignment.toe}
          valueText={t(STRINGS.units.degreeValue, { value: radiansToDegrees(toeRad).toFixed(2) })}
          value={toeRad}
          range={TOE_RANGE}
          onChange={(next) => setToe(snapToStep(next, TOE_RANGE.step))}
        />

        <AdvancedSuspension axle={axle} />
      </div>
    </SettingsCard>
  );
}
