import { useId } from "react";

import { Label } from "@/components/ui/label";
import { SettingsCard } from "@/components/ui/settings-card";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { bodyPartsFor, slotsWithChoices } from "@/constants/bodyParts";
import { useFitmentStore, useUIStore } from "@/stores";
import { STRINGS } from "@/i18n/strings";
import { CarColorPicker } from "./CarColorPicker";
import type { BodySlot } from "@/types/bodyParts";

// One slot of bodywork. Which slot is the parent's to say; everything about
// what is in it comes from the store.
function BodyPartSelect({ slot }: { slot: BodySlot }) {
  const id = useId();
  const model = useFitmentStore((state) => state.model);
  const selected = useFitmentStore((state) => state.appearance.parts[slot]);
  const setBodyPart = useFitmentStore((state) => state.setBodyPart);
  const setFocusedPart = useUIStore((state) => state.setFocusedPart);

  const parts = bodyPartsFor(model, slot);

  return (
    <div className="space-y-1.5">
      <Label htmlFor={id} className="text-xs text-muted-foreground">
        {STRINGS.car.bodySlots[slot]}
      </Label>
      <Select
        value={selected}
        onValueChange={(value) => setBodyPart(slot, value)}
        onOpenChange={(open) => setFocusedPart(open ? slot : null)}
      >
        <SelectTrigger id={id} className="h-9">
          <SelectValue />
        </SelectTrigger>
        <SelectContent className="max-h-72 bg-white text-black border shadow-md">
          {parts.map((part) => (
            <SelectItem key={part.value} value={part.value}>
              {part.label}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </div>
  );
}

export function CarCustomizationSettings() {
  const model = useFitmentStore((state) => state.model);

  return (
    <SettingsCard title={STRINGS.car.customizationTitle}>
      <div className="space-y-4">
        <CarColorPicker />

        {slotsWithChoices(model).map((slot) => (
          <BodyPartSelect key={slot} slot={slot} />
        ))}

        <p className="text-xs text-muted-foreground">{STRINGS.car.customizationBlurb}</p>
      </div>
    </SettingsCard>
  );
}
