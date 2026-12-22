import { createClient } from "@supabase/supabase-js";

import { isRecoveryLink } from "@/utils/recoveryLink";

const supabaseUrl = "https://mqssxezjhxadweeoxsjf.supabase.co";
const supabaseKey = import.meta.env.VITE_SUPABASE_KEY || "";

// Read before the client exists: it takes the link's details out of the address,
// often before the reset page has finished loading.
export const OPENED_FROM_RECOVERY_LINK = isRecoveryLink(window.location.href);

export const supabase = createClient(supabaseUrl, supabaseKey);
