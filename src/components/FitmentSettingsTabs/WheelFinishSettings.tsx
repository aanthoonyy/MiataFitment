import { useState } from "react";

import { Label } from "@/components/ui/label";
import { SettingsCard } from "@/components/ui/settings-card";
import { useFitmentStore, useUIStore } from "@/stores";
import {
  WHEEL_COLOR_PRESETS,
  WHEEL_PARTS,
  WHEEL_SURFACES,
  type WheelPartFinish,
  type WheelPartRole,
} from "@/constants/wheelFinish";
import {
  isThreePiece,
  WHEEL_DESIGNS,
  wheelThumbnailPath,
  type WheelDesign,
} from "@/constants/wheelDesigns";
import { STRINGS } from "@/i18n/strings";
import ColorWheelPicker from "./ColorWheelPicker";

const PRESETS = WHEEL_COLOR_PRESETS.map((preset) => ({
  ...preset,
  label: STRINGS.wheels.colors[preset.key],
}));

// A row of buttons where exactly one is on.
function Segmented<T extends string>({
  options,
  selected,
  label,
  onSelect,
}: {
  options: readonly T[];
  selected: T;
  label: (option: T) => string;
  onSelect: (option: T) => void;
}) {
  return (
    <div className="flex gap-1 rounded-md border p-1">
      {options.map((option) => (
        <button
          key={option}
          type="button"
          onClick={() => onSelect(option)}
          className={[
            "flex-1 rounded px-2 py-1 text-xs transition",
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

const DesignThumbnail = ({ design, className }: { design: WheelDesign; className: string }) => {
  const src = wheelThumbnailPath(design);
  return src ? (
    <img src={src} alt="" loading="lazy" className={className} />
  ) : (
    // A design with no model has nothing to render, so it gets a plain disc.
    <div className={`${className} rounded-full border-4 border-muted-foreground/30`} />
  );
};

// The current design, with a grid of every design to pick from behind it.
// Pictures rather than a list, since names like "E05" say nothing on their own.
const DesignPicker = () => {
  const wheelDesign = useFitmentStore((state) => state.wheelDesign);
  const setWheelDesign = useFitmentStore((state) => state.setWheelDesign);
  const setFocusedPart = useUIStore((state) => state.setFocusedPart);
  const [open, setOpen] = useState(false);

  const current = WHEEL_DESIGNS.find((design) => design.value === wheelDesign);

  const toggle = (next: boolean) => {
    setOpen(next);
    setFocusedPart(next ? "wheels" : null);
  };

  return (
    <div className="space-y-2">
      <Label className="text-xs text-muted-foreground">{STRINGS.wheels.design}</Label>
      <button
        type="button"
        onClick={() => toggle(!open)}
        aria-expanded={open}
        className="flex w-full items-center gap-3 rounded-md border px-2 py-1.5 text-left hover:bg-muted"
      >
        <DesignThumbnail design={wheelDesign} className="h-10 w-10 shrink-0" />
        <span className="flex-1 text-sm font-medium">{current?.label}</span>
        <span className="text-xs text-muted-foreground">{STRINGS.wheels.changeDesign}</span>
      </button>

      {open && (
        <div className="grid max-h-72 grid-cols-4 gap-1.5 overflow-y-auto rounded-md border p-1.5">
          {WHEEL_DESIGNS.map((design) => (
            <button
              key={design.value}
              type="button"
              title={design.label}
              onClick={() => {
                setWheelDesign(design.value);
                toggle(false);
              }}
              className={[
                "relative flex flex-col items-center gap-0.5 rounded-md p-1 transition",
                design.value === wheelDesign
                  ? "bg-muted ring-2 ring-foreground"
                  : "hover:bg-muted",
              ].join(" ")}
            >
              <DesignThumbnail design={design.value} className="aspect-square w-full" />
              <span className="w-full truncate text-center text-[10px]">{design.label}</span>
              {design.threePiece && (
                <span className="absolute right-0.5 top-0.5 rounded bg-foreground/80 px-1 text-[8px] text-background">
                  {STRINGS.wheels.threePiece}
                </span>
              )}
            </button>
          ))}
        </div>
      )}
    </div>
  );
};

function describeFinish(finish: WheelPartFinish): string {
  const preset = PRESETS.find((p) => p.hex === finish.hex.toLowerCase());
  return `${preset?.label ?? finish.hex.toUpperCase()} · ${STRINGS.wheels.surfaces[finish.surface]}`;
}

// One colourable part: a summary row, which opens onto presets, the surface,
// and the colour wheel.
const PartRow = ({
  part,
  label,
  open,
  onToggle,
}: {
  part: WheelPartRole;
  label: string;
  open: boolean;
  onToggle: () => void;
}) => {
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
        <span
          className="h-5 w-5 shrink-0 rounded-full border"
          style={{ backgroundColor: finish.hex }}
        />
        <span className="w-16 text-sm font-medium">{label}</span>
        <span className="flex-1 truncate text-xs text-muted-foreground">
          {describeFinish(finish)}
        </span>
        <span className={`text-muted-foreground transition ${open ? "rotate-90" : ""}`}>›</span>
      </button>

      {open && (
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
                  finish.hex.toLowerCase() === preset.hex
                    ? "ring-2 ring-offset-1 ring-foreground"
                    : "hover:scale-105",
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
      )}
    </div>
  );
};

const WheelFinishSettings = () => {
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
};

export default WheelFinishSettings;
