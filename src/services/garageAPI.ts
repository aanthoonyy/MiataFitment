import { supabase } from "@/lib/supabase";
import type { SavedConfig, SavedConfigPayload } from "@/types/garage";
import { readSavedConfig, readSavedConfigs } from "@/utils/savedConfig";

function requireSavedConfig(row: unknown): SavedConfig {
  const config = readSavedConfig(row);
  if (!config) throw new Error("The garage returned a row without an id");
  return config;
}

export async function createGarageConfig(args: {
  userId: string;
  name: string;
  payload: SavedConfigPayload;
}): Promise<SavedConfig> {
  const { userId, name, payload } = args;

  const { data, error } = await supabase
    .from("garage_configs")
    .insert({
      user_id: userId,
      name,
      payload,
    })
    .select("id,name,updated_at")
    .single();

  if (error) throw error;

  return requireSavedConfig(data);
}

export async function listGarageConfigs(
  userId: string
): Promise<SavedConfig[]> {
  const { data, error } = await supabase
    .from("garage_configs")
    .select("id,name,updated_at,payload")
    .eq("user_id", userId)
    .order("updated_at", { ascending: false });

  if (error) throw error;

  return readSavedConfigs(data);
}

export async function updateGarageConfig(args: {
  id: string;
  payload: SavedConfigPayload;
}): Promise<SavedConfig> {
  const { id, payload } = args;

  const { data, error } = await supabase
    .from("garage_configs")
    .update({ payload, updated_at: new Date().toISOString() })
    .eq("id", id)
    .select("id,name,updated_at")
    .single();

  if (error) throw error;

  return requireSavedConfig(data);
}

export async function deleteGarageConfig(id: string) {
  const { error } = await supabase.from("garage_configs").delete().eq("id", id);

  if (error) throw error;
}
