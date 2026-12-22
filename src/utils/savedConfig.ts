import { STRINGS } from "@/i18n/strings";
import type { SavedConfig } from "@/types/garage";

function text(value: unknown): string | undefined {
  return typeof value === "string" && value.trim() ? value : undefined;
}

// Without an id a build can't be updated or deleted, so it is dropped. Anything
// else missing is filled in, to keep the build itself reachable.
export function readSavedConfig(input: unknown): SavedConfig | null {
  if (typeof input !== "object" || input === null) return null;
  const row = input as Record<string, unknown>;

  const id = typeof row.id === "number" ? String(row.id) : text(row.id);
  if (!id) return null;

  return {
    id,
    name: text(row.name) ?? STRINGS.garage.untitled,
    updatedAt: text(row.updatedAt) ?? text(row.updated_at) ?? "",
    payload: row.payload,
  };
}

export function readSavedConfigs(input: unknown): SavedConfig[] {
  return Array.isArray(input) ? input.flatMap((row) => readSavedConfig(row) ?? []) : [];
}
