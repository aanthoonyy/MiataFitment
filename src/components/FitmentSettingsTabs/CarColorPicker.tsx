import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { CAR_COLOR_PRESETS } from "@/constants/carColors";
import { useFitmentStore } from "@/stores";
import { STRINGS } from "@/i18n/strings";
import ColorWheelPicker from "./ColorWheelPicker";

const METALLIC_CHECKBOX_ID = "car-metallic";

const PRESETS = CAR_COLOR_PRESETS.map((preset) => ({
  ...preset,
  label: STRINGS.car.colors[preset.key],
}));

const CarColorPicker = () => {
  const carColor = useFitmentStore((state) => state.appearance.paint.hex);
  const setCarColor = useFitmentStore((state) => state.setCarColor);
  const carMetallic = useFitmentStore((state) => state.appearance.paint.metallic);
  const setCarMetallic = useFitmentStore((state) => state.setCarMetallic);

  return (
    <div className="space-y-3">
      <ColorWheelPicker
        label={STRINGS.car.color}
        hex={carColor}
        onChange={setCarColor}
        presets={PRESETS}
      />

      <div className="flex items-center gap-2">
        <Checkbox
          id={METALLIC_CHECKBOX_ID}
          checked={carMetallic}
          onCheckedChange={(value) => setCarMetallic(value === true)}
        />
        <Label
          htmlFor={METALLIC_CHECKBOX_ID}
          className="text-xs text-muted-foreground"
        >
          {STRINGS.car.colorMetallic}
        </Label>
      </div>
    </div>
  );
};

export default CarColorPicker;
