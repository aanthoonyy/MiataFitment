import type { SavedConfig } from "@/types/garage";

export type ConfigListProps = {
  configs: SavedConfig[];

  onLoad: (id: string) => void;
  onDelete: (id: string) => void;
};

export interface ConfigRowProps {
  config: SavedConfig;
  onLoad: () => void;
  onDelete: () => void;
}

export type SaveConfigRowProps = {
  saveName: string;
  setSaveName: (name: string) => void;

  helperText: string;

  canSave: boolean;
  nameTaken: boolean;
  isAtLimit: boolean;

  saveOpen: boolean;
  setSaveOpen: (open: boolean) => void;

  onSave: () => void;
  onOverwrite: () => void;
};
