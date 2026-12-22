import { Label } from "@/components/ui/label";
import { SettingsCard } from "@/components/ui/settings-card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { isCarModel } from "@/constants/wheelPositions";
import { useFitmentStore } from "@/stores";
import { STRINGS } from "@/i18n/strings";
import { CarCustomizationSettings } from "./CarCustomizationSettings";
import type { CarModel } from "@/types/car";

// Which generations can be picked, and which are modelled well enough to offer.
const GENERATIONS: readonly { value: CarModel; selectable: boolean }[] = [
  { value: "na", selectable: true },
  { value: "nb", selectable: true },
  { value: "nb2", selectable: true },
  { value: "nc", selectable: false },
  { value: "nd", selectable: true },
];

export function CarSelectionSettings() {
  const model = useFitmentStore((state) => state.model);
  const setModel = useFitmentStore((state) => state.setModel);

  return (
    <div className="space-y-4">
      <SettingsCard title={STRINGS.car.selectionTitle}>
        <div className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="generation" className="text-xs text-muted-foreground">
              {STRINGS.car.generation}
            </Label>

            <Select
              value={model}
              onValueChange={(value) => {
                if (isCarModel(value)) setModel(value);
              }}
            >
              <SelectTrigger id="generation" className="h-9">
                <SelectValue placeholder={STRINGS.car.generationPlaceholder} />
              </SelectTrigger>

              <SelectContent className="bg-white text-black border shadow-md">
                {GENERATIONS.map((generation) => (
                  <SelectItem key={generation.value} value={generation.value} disabled={!generation.selectable}>
                    {STRINGS.car.generations[generation.value]}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <p className="text-xs text-muted-foreground">{STRINGS.car.generationBlurb}</p>
        </div>
      </SettingsCard>

      <CarCustomizationSettings />
    </div>
  );
}
