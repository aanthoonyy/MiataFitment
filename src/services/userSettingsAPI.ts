import { supabase } from "@/lib/supabase";
import type { UserSettings } from "@/types/settings";

const readMetric = (row: { metric: unknown }): boolean => row.metric === true;

export async function getUserSettings(userId: string): Promise<UserSettings | null> {
  const { data, error } = await supabase.from("user_settings").select("metric").eq("user_id", userId).maybeSingle();

  if (error) throw error;
  if (!data) return null;

  return { metric: readMetric(data) };
}

export async function saveUserSettings(args: { userId: string; metric: boolean }): Promise<UserSettings> {
  const { userId, metric } = args;

  const { data, error } = await supabase
    .from("user_settings")
    .upsert(
      {
        user_id: userId,
        metric,
      },
      { onConflict: "user_id" },
    )
    .select("metric")
    .single();

  if (error) throw error;

  return { metric: readMetric(data) };
}
