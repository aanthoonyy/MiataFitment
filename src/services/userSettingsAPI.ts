import { supabase } from "@/lib/supabase";

export type UserSettings = {
  id: string;
  userId: string;
  metric: boolean;
};

export async function getUserSettings(userId: string): Promise<UserSettings | null> {
  const { data, error } = await supabase
    .from("user_settings")
    .select("id,user_id,metric")
    .eq("user_id", userId)
    .maybeSingle();

  if (error) throw error;
  if (!data) return null;

  return {
    id: data.id,
    userId: data.user_id,
    metric: data.metric,
  };
}

export async function saveUserSettings(args: {
  userId: string;
  metric: boolean;
}): Promise<UserSettings> {
  const { userId, metric } = args;

  const { data, error } = await supabase
    .from("user_settings")
    .upsert(
      {
        user_id: userId,
        metric,
      },
      { onConflict: "user_id" }
    )
    .select("id,user_id,metric")
    .single();

  if (error) throw error;

  return {
    id: data.id,
    userId: data.user_id,
    metric: data.metric,
  };
}
