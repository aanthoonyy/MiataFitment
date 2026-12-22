import { SettingsCard } from "@/components/ui/settings-card";
import { Slider } from "@/components/ui/slider";
import { useSetting } from "@/hooks/useSetting";
import { STRINGS } from "@/i18n/strings";

const SPRING_PRESETS = [
  { label: STRINGS.car.springPresets.floaty, value: 100 },
  { label: STRINGS.car.springPresets.stockish, value: 2500 },
  { label: STRINGS.car.springPresets.coilover, value: 7000 },
  { label: STRINGS.car.springPresets.stancy, value: 20000 },
] as const;

type SpringPreset = (typeof SPRING_PRESETS)[number];

function closestPreset(springRateLbIn: number): SpringPreset {
  const distanceTo = (preset: SpringPreset) => Math.abs(springRateLbIn - preset.value);
  return SPRING_PRESETS.reduce<SpringPreset>(
    (best, preset) => (distanceTo(preset) < distanceTo(best) ? preset : best),
    SPRING_PRESETS[0],
  );
}

const SpringRateSettings = () => {
  const [springRateLbIn, setSpringRateLbIn] = useSetting("springRateLbIn");

  const selected = closestPreset(springRateLbIn);

  return (
    <SettingsCard title={STRINGS.car.suspensionTitle}>
      <div className="space-y-4">
        <div className="space-y-1.5">
          <div className="flex items-baseline justify-between gap-2">
            <span className="text-xs font-medium leading-none text-muted-foreground">{STRINGS.car.springRate}</span>

            <span className="text-[11px] text-muted-foreground">{selected.label}</span>
          </div>

          {/* Discrete 4-step slider: value is 0..3 */}
          <Slider
            aria-label={STRINGS.car.springRate}
            aria-valuetext={selected.label}
            value={[SPRING_PRESETS.indexOf(selected)]}
            min={0}
            max={SPRING_PRESETS.length - 1}
            step={1}
            onValueChange={([index = 0]) => setSpringRateLbIn((SPRING_PRESETS[index] ?? selected).value)}
          />

          <div className="grid grid-cols-4 text-[10px] text-muted-foreground mt-2">
            {SPRING_PRESETS.map((preset) => (
              <div
                key={preset.label}
                className={["text-center", preset === selected ? "text-foreground font-medium" : ""].join(" ")}
              >
                {preset.label}
              </div>
            ))}
          </div>

          <p className="text-xs text-muted-foreground">
            {STRINGS.car.springRateBlurb}
            <br />
            <strong>{STRINGS.car.springRateWip}</strong>
            {STRINGS.car.springRateWipRest}
          </p>
        </div>
      </div>
    </SettingsCard>
  );
};

export default SpringRateSettings;
