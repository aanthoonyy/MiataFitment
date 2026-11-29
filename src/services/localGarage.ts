import type { SavedConfig, SavedConfigPayload } from "@/types/garage";

// Garage for visitors without an account. Lives in this browser only, so it
// disappears with cleared site data — the UI says as much and points at sign-up.
const STORAGE_KEY = "mf-local-garage";

function readAll(): SavedConfig[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    const parsed: unknown = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? (parsed as SavedConfig[]) : [];
  } catch {
    return [];
  }
}

function writeAll(configs: SavedConfig[]) {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(configs));
  } catch (e) {
    // Storage full or blocked; surface it like a failed network save.
    console.error("Couldn't save the garage to this browser", e);
    throw e;
  }
}

export async function listLocalConfigs(): Promise<SavedConfig[]> {
  return readAll();
}

export async function createLocalConfig(args: { name: string; payload: SavedConfigPayload }): Promise<SavedConfig> {
  const saved: SavedConfig = {
    id: crypto.randomUUID(),
    name: args.name,
    updatedAt: new Date().toISOString(),
    payload: args.payload,
  };
  writeAll([saved, ...readAll()]);
  return saved;
}

export async function updateLocalConfig(args: { id: string; payload: SavedConfigPayload }): Promise<SavedConfig> {
  const updatedAt = new Date().toISOString();
  const configs = readAll().map((c) => (c.id === args.id ? { ...c, payload: args.payload, updatedAt } : c));
  writeAll(configs);
  const updated = configs.find((c) => c.id === args.id);
  if (!updated) throw new Error(`No local config ${args.id}`);
  return updated;
}

export async function deleteLocalConfig(id: string): Promise<void> {
  writeAll(readAll().filter((c) => c.id !== id));
}
