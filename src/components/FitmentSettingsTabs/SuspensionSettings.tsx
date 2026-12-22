import { Field } from "@/components/ui/field";
import { SettingsCard } from "@/components/ui/settings-card";
import { Slider } from "@/components/ui/slider";
import { useSetting } from "@/hooks/useSetting";
import { inchesToMm, radiansToDegrees } from "@/utils/unitConversions";
import { useFitmentStore } from "@/stores";
import { useUserSettingsStore } from "@/stores/userSettingsStore";
import { ALIGNMENT_KEYS } from "@/constants/alignmentKeys";
import type { Axle } from "@/constants/wheelPositions";
import { STRINGS, t } from "@/i18n/strings";
import {
  CAMBER_RANGE,
  CASTER_RANGE,
  RIDE_HEIGHT_RANGE,
  STOCK_RIDE_HEIGHT,
  TOE_RANGE,
  hubToFenderAtRest,
} from "@/utils/suspensionGeometry";

interface SuspensionSettingsProps {
  /** Display only — never read to decide behaviour. That is `axle`'s job. */
  title: string;
  axle: Axle;
}

type Range = { min: number; max: number; step: number };

// Matches what the readout used to show before the conversion moved out of a
// helper that rounded on your behalf.
const MM_DECIMALS = 2;
const INCH_DECIMALS = 2;

const snapToStep = (value: number, step: number) => Math.round(value / step) * step;

function AlignmentSlider({
  id,
  label,
  valueText,
  value,
  range,
  onChange,
}: {
  id: string;
  label: string;
  valueText: string;
  value: number;
  range: Range;
  onChange: (value: number) => void;
}) {
  return (
    <Field id={id} label={label} valueText={valueText} className="space-y-2">
      <Slider
        id={id}
        aria-label={label}
        aria-valuetext={valueText}
        value={[value]}
        min={range.min}
        max={range.max}
        step={range.step}
        onValueChange={([next = value]) => onChange(next)}
      />
    </Field>
  );
}

export function SuspensionSettings({ title, axle }: SuspensionSettingsProps) {
  const keys = ALIGNMENT_KEYS[axle];
  const model = useFitmentStore((state) => state.model);
  const [rideHeightFt, setRideHeight] = useSetting(keys.rideHeightFt);
  const [camberDeg, setCamber] = useSetting(keys.camberDeg);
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
          value={camberDeg}
          range={CAMBER_RANGE}
          onChange={(next) => setCamber(snapToStep(next, CAMBER_RANGE.step))}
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
      </div>
    </SettingsCard>
  );
}
