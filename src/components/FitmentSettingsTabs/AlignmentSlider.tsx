import { Field } from "@/components/ui/field";
import { Slider } from "@/components/ui/slider";
import type { AlignmentSliderProps } from "@/types/props/settings";

export function AlignmentSlider({ id, label, valueText, value, range, onChange }: AlignmentSliderProps) {
  return (
    <Field id={id} label={label} valueText={valueText} className="space-y-2">
      <Slider
        id={id}
        aria-label={label}
        aria-valuetext={valueText}
        value={[value]}
        min={range.min}
        max={range.max}
        step={range.step}
        onValueChange={([next = value]) => onChange(next)}
      />
    </Field>
  );
}
