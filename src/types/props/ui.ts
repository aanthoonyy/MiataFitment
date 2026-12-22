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
