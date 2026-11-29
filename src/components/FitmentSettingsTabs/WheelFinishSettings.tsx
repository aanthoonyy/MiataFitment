import { useState } from "react";

import { Label } from "@/components/ui/label";
import { SettingsCard } from "@/components/ui/settings-card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useFitmentStore, useUIStore } from "@/stores";
import {
  WHEEL_COLOR_PRESETS,
  WHEEL_PARTS,
  WHEEL_SURFACES,
  type WheelPartRole,
} from "@/constants/wheelFinish";
import { isThreePiece, WHEEL_DESIGNS, type WheelDesign } from "@/constants/wheelDesigns";
import { STRINGS } from "@/i18n/strings";
import ColorWheelPicker from "./ColorWheelPicker";

const PRESETS = WHEEL_COLOR_PRESETS.map((preset) => ({
  ...preset,
  label: STRINGS.wheels.colors[preset.key],
}));

// A row of buttons where exactly one is on, for picking a part or a surface.
function Segmented<T extends string>({
  options,
  selected,
  label,
  onSelect,
  isDisabled = () => false,
}: {
  options: readonly T[];
  selected: T;
  label: (option: T) => string;
  onSelect: (option: T) => void;
  isDisabled?: (option: T) => boolean;
}) {
  return (
    <div className="flex gap-1 rounded-md border p-1">
      {options.map((option) => (
        <button
          key={option}
          type="button"
          disabled={isDisabled(option)}
          onClick={() => onSelect(option)}
          className={[
            "flex-1 rounded px-2 py-1 text-xs transition disabled:opacity-40 disabled:pointer-events-none",
            option === selected
              ? "bg-foreground text-background"
              : "text-muted-foreground hover:bg-muted",
          ].join(" ")}
        >
          {label(option)}
        </button>
      ))}
    </div>
  );
}

const WheelFinishSettings = () => {
  const wheelDesign = useFitmentStore((state) => state.wheelDesign);
  const setWheelDesign = useFitmentStore((state) => state.setWheelDesign);
  const setFocusedPart = useUIStore((state) => state.setFocusedPart);
  const [chosenPart, setPart] = useState<WheelPartRole>("face");
  const threePiece = useFitmentStore((state) => isThreePiece(state.wheelDesign));
  // Only a three-piece wheel has a lip and hardware of its own to colour.
  const part = threePiece ? chosenPart : "face";
  const finish = useFitmentStore((state) => state.appearance.wheels[part]);
  const setWheelPartFinish = useFitmentStore((state) => state.setWheelPartFinish);

  return (
    <SettingsCard title={STRINGS.wheels.finishTitle}>
      <div className="space-y-3">
        <div className="space-y-1.5">
          <Label className="text-xs text-muted-foreground">
            {STRINGS.wheels.design}
          </Label>
          <Select
            value={wheelDesign}
            onValueChange={(value) => setWheelDesign(value as WheelDesign)}
            onOpenChange={(open) => setFocusedPart(open ? "wheels" : null)}
          >
            <SelectTrigger className="h-9">
              <SelectValue placeholder={STRINGS.wheels.designPlaceholder} />
            </SelectTrigger>
            {/* Far more designs than fit on screen, so cap the list and let
                it scroll rather than running the full window height. */}
            <SelectContent className="max-h-72 bg-white text-black border shadow-md">
              {WHEEL_DESIGNS.map((design) => (
                <SelectItem key={design.value} value={design.value}>
                  {design.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        <Segmented
          options={WHEEL_PARTS}
          selected={part}
          label={(option) => STRINGS.wheels.parts[option]}
          onSelect={setPart}
          isDisabled={(option) => !threePiece && option !== "face"}
        />
        <ColorWheelPicker
          label={STRINGS.wheels.color}
          hex={finish.hex}
          onChange={(hex) => setWheelPartFinish(part, { hex })}
          presets={PRESETS}
        />
        <Segmented
          options={WHEEL_SURFACES}
          selected={finish.surface}
          label={(option) => STRINGS.wheels.surfaces[option]}
          onSelect={(surface) => setWheelPartFinish(part, { surface })}
        />
      </div>
    </SettingsCard>
  );
};

export default WheelFinishSettings;
