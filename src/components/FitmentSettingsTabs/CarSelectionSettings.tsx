
import { Label } from "@/components/ui/label";
import { SettingsCard } from "@/components/ui/settings-card";
import { Slider } from "@/components/ui/slider";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useSetting } from "@/hooks/useSetting";
import { useFitmentStore, type CarModel } from "@/stores";
import { STRINGS } from "@/i18n/strings";
import { CarCustomizationSettings } from "./CarCustomizationSettings";

const SPRING_PRESETS = [
  { label: STRINGS.car.springPresets.floaty, value: 100 },
  { label: STRINGS.car.springPresets.stockish, value: 2500 },
  { label: STRINGS.car.springPresets.coilover, value: 7000 },
  { label: STRINGS.car.springPresets.stancy, value: 20000 },
] as const;

// Which generations can be picked, and which are modelled well enough to offer.
const GENERATIONS: readonly { value: CarModel; selectable: boolean }[] = [
  { value: "na", selectable: true },
  { value: "nb", selectable: true },
  { value: "nc", selectable: false },
  { value: "nd", selectable: true },
];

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

const CarSelectionSettings = () => {
  const model = useFitmentStore((state) => state.model);
  const setModel = useFitmentStore((state) => state.setModel);
  const [springRateLbIn, setSpringRateLbIn] = useSetting("springRateLbIn");

  const safeSpringRateLbIn = Number.isFinite(springRateLbIn)
    ? springRateLbIn
    : FALLBACK_SPRING_RATE_LB_IN;
  const presetIndex = closestPresetIndex(safeSpringRateLbIn);

  return (
    <div className="space-y-4">
      <SettingsCard title={STRINGS.car.selectionTitle}>
        <div className="space-y-4">
          <div className="space-y-1.5">
            <Label className="text-xs text-muted-foreground">
              {STRINGS.car.generation}
            </Label>

            <Select
              value={model}
              onValueChange={(value) => setModel(value as CarModel)}
            >
              <SelectTrigger className="h-9">
                <SelectValue placeholder={STRINGS.car.generationPlaceholder} />
              </SelectTrigger>

              <SelectContent className="bg-white text-black border shadow-md">
                {GENERATIONS.map((generation) => (
                  <SelectItem
                    key={generation.value}
                    value={generation.value}
                    disabled={!generation.selectable}
                  >
                    {STRINGS.car.generations[generation.value]}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>

          </div>

          <p className="text-sm text-muted-foreground leading-relaxed">
            {STRINGS.car.generationBlurb}
          </p>
        </div>
      </SettingsCard>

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

      <CarCustomizationSettings />
    </div>
  );
};

export default CarSelectionSettings;
