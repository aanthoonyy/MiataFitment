import type { User } from "@supabase/supabase-js";

import { STRINGS } from "@/i18n/strings";

export function displayNameOf(user: User): string {
  const chosenName: unknown = user.user_metadata.displayName;
  return (typeof chosenName === "string" ? chosenName : "") || user.email || STRINGS.account.fallbackName;
}
