import { supabase } from "@/lib/supabase";

// Counting is best effort: it must never get in the way of opening the shop.
export async function trackButtonClick(): Promise<void> {
  const { error } = await supabase.rpc("increment_analytics_clicks");
  if (error) console.warn("Couldn't count a shop click", error);
}
