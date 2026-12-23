import type * as React from "react";
import type { SettingRange } from "@/types/settings";

export interface FieldProps {
  id: string;
  label: string;
  /** Unit of the value, shown greyed beside the label. */
  unit?: string;
  /** Current value, formatted for reading. Sliders show it, inputs do not. */
  valueText?: string;
  className?: string;
  children: React.ReactNode;
}

export interface NumberFieldProps {
  id: string;
  label: string;
  value: number;
  range: SettingRange;
  onChange: (value: number) => void;
  disabled?: boolean;
  className?: string;
}

export interface SettingsCardProps {
  title: string;
  /** Rendered opposite the title, for a toggle that governs the whole card. */
  action?: React.ReactNode;
  /** Greys the card out when its values are being driven from somewhere else. */
  dimmed?: boolean;
  className?: string;
  children: React.ReactNode;
}

export interface PictureOption<T extends string> {
  value: T;
  label: string;
  /** null when there is nothing to picture, which shows a plain disc. */
  picture: string | null;
  badge?: string;
}

export interface PicturePickerProps<T extends string> {
  label: string;
  options: readonly PictureOption<T>[];
  selected: T;
  /** Wheels are square; body parts are wider than they are tall. */
  shape: "square" | "wide";
  open: boolean;
  onOpenChange: (open: boolean) => void;
  onSelect: (value: T) => void;
}
