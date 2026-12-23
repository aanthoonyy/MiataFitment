import type { User } from "@supabase/supabase-js";
import type { SettingRange, Settings } from "@/types/settings";
import type { Axle } from "@/types/car";
import type { BodySlot } from "@/types/bodyParts";
import type { ColorPreset } from "@/types/color";
import type { WheelPartRole } from "@/types/appearance";

export interface AccountSettingsProps {
  user: User | null;
}

// One measurement that exists on both axles, and which setting holds it for
// each. The spec is what makes a tab a list of measurements rather than eight
// hand-wired inputs.
export interface AxleFieldSpec {
  id: string;
  label: string;
  unit: string;
  range: SettingRange;
  keys: Record<Axle, keyof Settings>;
}

export interface AxleNumberFieldsProps {
  axle: Axle;
  fields: readonly AxleFieldSpec[];
  disabled?: boolean;
}

export interface AxleNumberFieldProps {
  axle: Axle;
  field: AxleFieldSpec;
  disabled?: boolean;
}

export interface ColorWheelPickerProps {
  label: string;
  hex: string;
  onChange: (hex: string) => void;
  presets: readonly ColorPreset[];
}

export interface MatchFrontToggleProps {
  id: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export interface SuspensionSettingsProps {
  /** Display only — never read to decide behaviour. That is `axle`'s job. */
  title: string;
  axle: Axle;
}

export interface SuspensionArmPickerProps {
  axle: Axle;
}

export interface AlignmentSliderProps {
  id: string;
  label: string;
  valueText: string;
  value: number;
  range: SettingRange;
  onChange: (value: number) => void;
}

// A row of buttons where exactly one is on.
export interface SegmentedProps<T extends string> {
  options: readonly T[];
  selected: T;
  label: (option: T) => string;
  onSelect: (option: T) => void;
}

// One colourable part: a summary row, which opens onto presets, the surface,
// and the colour wheel.
export interface PartRowProps {
  part: WheelPartRole;
  label: string;
  open: boolean;
  onToggle: () => void;
}

export interface PreferenceToggleProps {
  label: string;
  blurb: string;
  checked: boolean;
  disabled?: boolean;
  onChange: (checked: boolean) => void;
}

export interface BodyPartPickerProps {
  slot: BodySlot;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}
