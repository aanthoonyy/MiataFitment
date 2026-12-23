import { useState } from "react";

import { PicturePicker } from "@/components/ui/picture-picker";
import { SettingsCard } from "@/components/ui/settings-card";
import { useFitmentStore, useUIStore } from "@/stores";
import { WHEEL_COLOR_PRESETS, WHEEL_PARTS, WHEEL_SURFACES } from "@/constants/wheelFinish";
import { isThreePiece, WHEEL_DESIGNS, wheelThumbnailPath } from "@/constants/wheelDesigns";
import { STRINGS } from "@/i18n/strings";
import { ColorWheelPicker } from "./ColorWheelPicker";
import type { WheelPartFinish, WheelPartRole } from "@/types/appearance";
import type { PartRowProps, SegmentedProps } from "@/types/props/settings";

const PRESETS = WHEEL_COLOR_PRESETS.map((preset) => ({
  ...preset,
  label: STRINGS.wheels.colors[preset.key],
}));

function Segmented<T extends string>({ options, selected, label, onSelect }: SegmentedProps<T>) {
  return (
    <div className="flex gap-1 rounded-md border p-1">
      {options.map((option) => (
        <button
          key={option}
          type="button"
          onClick={() => onSelect(option)}
          className={[
            "flex-1 rounded px-2 py-1 text-xs transition",
            option === selected ? "bg-foreground text-background" : "text-muted-foreground hover:bg-muted",
          ].join(" ")}
        >
          {label(option)}
        </button>
      ))}
    </div>
  );
}

const DESIGN_OPTIONS = WHEEL_DESIGNS.map(({ value, label, threePiece }) => ({
  value,
  label,
  picture: wheelThumbnailPath(value),
  badge: threePiece ? STRINGS.wheels.threePiece : undefined,
}));

function DesignPicker() {
  const wheelDesign = useFitmentStore((state) => state.wheelDesign);
  const setWheelDesign = useFitmentStore((state) => state.setWheelDesign);
  const setFocusedPart = useUIStore((state) => state.setFocusedPart);
  const [open, setOpen] = useState(false);

  return (
    <PicturePicker
      label={STRINGS.wheels.design}
      options={DESIGN_OPTIONS}
      selected={wheelDesign}
      shape="square"
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        setFocusedPart(next ? "wheels" : null);
      }}
      onSelect={setWheelDesign}
    />
  );
}

function describeFinish(finish: WheelPartFinish): string {
  const preset = PRESETS.find((p) => p.hex === finish.hex.toLowerCase());
  return `${preset?.label ?? finish.hex.toUpperCase()} · ${STRINGS.wheels.surfaces[finish.surface]}`;
}

function PartRow({ part, label, open, onToggle }: PartRowProps) {
  const finish = useFitmentStore((state) => state.appearance.wheels[part]);
  const setWheelPartFinish = useFitmentStore((state) => state.setWheelPartFinish);

  return (
    <div className="rounded-md border">
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        className="flex w-full items-center gap-3 px-2.5 py-2 text-left hover:bg-muted"
      >
        <span className="h-5 w-5 shrink-0 rounded-full border" style={{ backgroundColor: finish.hex }} />
        <span className="w-16 text-sm font-medium">{label}</span>
        <span className="flex-1 truncate text-xs text-muted-foreground">{describeFinish(finish)}</span>
        <span className={`text-muted-foreground transition ${open ? "rotate-90" : ""}`}>›</span>
      </button>

      {open ? (
        <div className="space-y-3 border-t p-2.5">
          <div className="grid grid-cols-7 gap-1.5">
            {PRESETS.map((preset) => (
              <button
                key={preset.key}
                type="button"
                title={preset.label}
                aria-label={preset.label}
                onClick={() => setWheelPartFinish(part, { hex: preset.hex })}
                className={[
                  "h-7 w-full rounded-md border transition",
                  finish.hex.toLowerCase() === preset.hex ? "ring-2 ring-offset-1 ring-foreground" : "hover:scale-105",
                ].join(" ")}
                style={{ backgroundColor: preset.hex }}
              />
            ))}
          </div>

          <Segmented
            options={WHEEL_SURFACES}
            selected={finish.surface}
            label={(option) => STRINGS.wheels.surfaces[option]}
            onSelect={(surface) => setWheelPartFinish(part, { surface })}
          />

          <ColorWheelPicker
            label={STRINGS.wheels.color}
            hex={finish.hex}
            onChange={(hex) => setWheelPartFinish(part, { hex })}
            presets={[]}
          />
        </div>
      ) : null}
    </div>
  );
}

export function WheelFinishSettings() {
  const threePiece = useFitmentStore((state) => isThreePiece(state.wheelDesign));
  const [openPart, setOpenPart] = useState<WheelPartRole | null>(null);

  // Only a three-piece wheel has a lip and hardware of its own to colour; a
  // one-piece wheel is a single casting, so it gets a single row.
  const parts = threePiece ? WHEEL_PARTS : (["face"] as const);

  return (
    <SettingsCard title={STRINGS.wheels.finishTitle}>
      <div className="space-y-4">
        <DesignPicker />

        <div className="space-y-1.5">
          {parts.map((part) => (
            <PartRow
              key={part}
              part={part}
              label={threePiece ? STRINGS.wheels.parts[part] : STRINGS.wheels.wholeWheel}
              open={openPart === part}
              onToggle={() => setOpenPart(openPart === part ? null : part)}
            />
          ))}
        </div>
      </div>
    </SettingsCard>
  );
}
