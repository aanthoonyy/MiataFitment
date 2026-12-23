import { useState } from "react";

import { PicturePicker } from "@/components/ui/picture-picker";
import { SettingsCard } from "@/components/ui/settings-card";
import { bodyPartPicturePath, bodyPartsFor, slotsWithChoices } from "@/constants/bodyParts";
import { useFitmentStore, useUIStore } from "@/stores";
import { STRINGS } from "@/i18n/strings";
import { CarColorPicker } from "./CarColorPicker";
import type { BodySlot } from "@/types/bodyParts";
import type { BodyPartPickerProps } from "@/types/props/settings";

// One slot of bodywork. Which slot, and whether it is the open one, is the
// parent's to say; everything about what is in it comes from the store.
function BodyPartPicker({ slot, open, onOpenChange }: BodyPartPickerProps) {
  const model = useFitmentStore((state) => state.model);
  const selected = useFitmentStore((state) => state.appearance.parts[slot]);
  const setBodyPart = useFitmentStore((state) => state.setBodyPart);

  const options = bodyPartsFor(model, slot).map((part) => ({
    value: part.value,
    label: part.label,
    picture: bodyPartPicturePath(model, slot, part),
  }));

  return (
    <PicturePicker
      label={STRINGS.car.bodySlots[slot]}
      options={options}
      selected={selected}
      shape="wide"
      open={open}
      onOpenChange={onOpenChange}
      onSelect={(value) => setBodyPart(slot, value)}
    />
  );
}

export function CarCustomizationSettings() {
  const model = useFitmentStore((state) => state.model);
  const setFocusedPart = useUIStore((state) => state.setFocusedPart);
  const [openSlot, setOpenSlot] = useState<BodySlot | null>(null);

  const showSlot = (slot: BodySlot | null) => {
    setOpenSlot(slot);
    setFocusedPart(slot);
  };

  return (
    <SettingsCard title={STRINGS.car.customizationTitle}>
      <div className="space-y-4">
        <CarColorPicker />

        {slotsWithChoices(model).map((slot) => (
          <BodyPartPicker
            key={slot}
            slot={slot}
            open={openSlot === slot}
            onOpenChange={(open) => showSlot(open ? slot : null)}
          />
        ))}

        <p className="text-xs text-muted-foreground">{STRINGS.car.customizationBlurb}</p>
      </div>
    </SettingsCard>
  );
}
