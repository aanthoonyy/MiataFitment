import { Label } from "@/components/ui/label";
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

// Shown when a persisted rate is missing or corrupt, so the slider still has a
// preset to sit on.
const FALLBACK_SPRING_RATE_LB_IN = 2500;

function closestPresetIndex(springRateLbIn: number) {
  let bestIndex = 0;
  let bestDistance = Infinity;
  for (let index = 0; index < SPRING_PRESETS.length; index++) {
    const distance = Math.abs(springRateLbIn - SPRING_PRESETS[index].value);
    if (distance < bestDistance) {
      bestDistance = distance;
      bestIndex = index;
    }
  }
  return bestIndex;
}

const SpringRateSettings = () => {
  const [springRateLbIn, setSpringRateLbIn] = useSetting("springRateLbIn");

  const safeSpringRateLbIn = Number.isFinite(springRateLbIn)
    ? springRateLbIn
    : FALLBACK_SPRING_RATE_LB_IN;
  const presetIndex = closestPresetIndex(safeSpringRateLbIn);

  return (
    <SettingsCard title={STRINGS.car.suspensionTitle}>
      <div className="space-y-4">
        <div className="space-y-1.5">
          <div className="flex items-baseline justify-between gap-2">
            <Label className="text-xs text-muted-foreground">
              {STRINGS.car.springRate}
            </Label>

            <span className="text-[11px] text-muted-foreground">
              {SPRING_PRESETS[presetIndex].label}
            </span>
          </div>

          {/* Discrete 4-step slider: value is 0..3 */}
          <Slider
            aria-label={STRINGS.car.springRate}
            aria-valuetext={SPRING_PRESETS[presetIndex].label}
            value={[presetIndex]}
            min={0}
            max={SPRING_PRESETS.length - 1}
            step={1}
            onValueChange={([index]) =>
              setSpringRateLbIn(SPRING_PRESETS[index].value)
            }
          />

          <div className="grid grid-cols-4 text-[10px] text-muted-foreground mt-2">
            {SPRING_PRESETS.map((preset, index) => (
              <div
                key={preset.label}
                className={[
                  "text-center",
                  index === presetIndex ? "text-foreground font-medium" : "",
                ].join(" ")}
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
