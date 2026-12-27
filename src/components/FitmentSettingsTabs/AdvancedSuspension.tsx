import { ChevronDown } from "lucide-react";
import { useState } from "react";

import { Separator } from "@/components/ui/separator";
import { offersUpperArms } from "@/constants/suspensionArms";
import { STRINGS, t } from "@/i18n/strings";
import { cn } from "@/lib/utils";
import { useFitmentStore } from "@/stores";
import type { AxleProps } from "@/types/props/settings";
import { lowerCamberDeg, upperCamberDeg, withLowerCamber, withUpperCamber } from "@/utils/camberSplit";
import { CAMBER_RANGE, UPPER_CAMBER_RANGE } from "@/utils/suspensionGeometry";
import { AlignmentSlider } from "./AlignmentSlider";

const degreesText = (deg: number) => t(STRINGS.units.degreeValue, { value: deg.toFixed(1) });

function LowerArmCamber({ axle }: AxleProps) {
  const lowerDeg = useFitmentStore((state) => lowerCamberDeg(state, axle));
  const updateSettings = useFitmentStore((state) => state.updateSettings);

  return (
    <AlignmentSlider
      id={`${axle}-lowerCamberDeg`}
      label={STRINGS.alignment.arms.lowerCamber}
      valueText={degreesText(lowerDeg)}
      value={lowerDeg}
      range={CAMBER_RANGE}
      onChange={(next) => updateSettings(withLowerCamber(useFitmentStore.getState(), axle, next))}
    />
  );
}

function UpperArmCamber({ axle }: AxleProps) {
  const upperDeg = useFitmentStore((state) => upperCamberDeg(state, axle));
  const updateSettings = useFitmentStore((state) => state.updateSettings);

  return (
    <AlignmentSlider
      id={`${axle}-upperCamberDeg`}
      label={STRINGS.alignment.arms.upperCamber}
      valueText={degreesText(upperDeg)}
      value={upperDeg}
      range={UPPER_CAMBER_RANGE}
      onChange={(next) => updateSettings(withUpperCamber(useFitmentStore.getState(), axle, next))}
    />
  );
}

export function AdvancedSuspension({ axle }: AxleProps) {
  const [open, setOpen] = useState(false);
  const hasUpperArms = useFitmentStore((state) => offersUpperArms(state.model));
  const contentId = `${axle}-advanced`;

  return (
    <div>
      <Separator className="mb-3" />
      <button
        type="button"
        aria-expanded={open}
        aria-controls={contentId}
        onClick={() => setOpen(!open)}
        className="flex w-full items-center justify-between rounded-md py-1 text-xs font-semibold text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand/60"
      >
        {STRINGS.alignment.arms.advanced}
        <ChevronDown aria-hidden className={cn("h-4 w-4 transition-transform", open && "rotate-180")} />
      </button>

      <div id={contentId} hidden={!open} className="space-y-4 pt-3">
        <LowerArmCamber axle={axle} />
        {hasUpperArms ? <UpperArmCamber axle={axle} /> : null}
      </div>
    </div>
  );
}
