import { Field } from "@/components/ui/field";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { ALIGNMENT_KEYS } from "@/constants/alignmentKeys";
import { ARM_SPECS, armSpec, offersArms } from "@/constants/suspensionArms";
import { STRINGS, t } from "@/i18n/strings";
import { cn } from "@/lib/utils";
import { useFitmentStore } from "@/stores";
import type { SuspensionArmPickerProps } from "@/types/props/settings";
import { readArmChoice } from "@/utils/readSuspensionArms";
import { isCamberPastReach, mostNegativeCamber } from "@/utils/suspensionGeometry";

function CamberReach({ axle }: SuspensionArmPickerProps) {
  const reachDeg = useFitmentStore(({ model, settings, arms }) =>
    mostNegativeCamber(
      { model, axle, rideHeightFt: settings[ALIGNMENT_KEYS[axle].rideHeightFt] },
      armSpec(model, axle, arms),
    ),
  );
  const pastReach = useFitmentStore(({ settings }) =>
    isCamberPastReach(settings[ALIGNMENT_KEYS[axle].camberDeg], reachDeg),
  );
  const template = pastReach ? STRINGS.alignment.arms.pastReach : STRINGS.alignment.arms.reach;

  return (
    <p className={cn("text-xs", pastReach ? "text-amber-700" : "text-muted-foreground")}>
      {t(template, { value: t(STRINGS.units.degreeValue, { value: reachDeg.toFixed(1) }) })}
    </p>
  );
}

export function SuspensionArmPicker({ axle }: SuspensionArmPickerProps) {
  const isOffered = useFitmentStore((state) => offersArms(state.model));
  const choice = useFitmentStore((state) => state.arms[axle]);
  const setArms = useFitmentStore((state) => state.setArms);
  if (!isOffered) return null;

  const id = `${axle}-arms`;
  return (
    <Field id={id} label={STRINGS.alignment.arms.label}>
      <Select value={choice} onValueChange={(value) => setArms(axle, readArmChoice(axle, value))}>
        <SelectTrigger id={id} className="h-9">
          <SelectValue />
        </SelectTrigger>
        <SelectContent className="bg-white text-black border shadow-md">
          {ARM_SPECS[axle].map((spec) => (
            <SelectItem key={spec.choice} value={spec.choice}>
              {STRINGS.alignment.arms.choices[spec.choice]}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <CamberReach axle={axle} />
    </Field>
  );
}
