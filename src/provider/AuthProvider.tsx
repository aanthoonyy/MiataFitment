import { useEffect, useState, type ReactNode } from "react";
import type { Session } from "@supabase/supabase-js";

import { AuthContext } from "@/hooks/useAuth";
import { STRINGS } from "@/i18n/strings";
import { currentSession, onSessionChange, signOut } from "@/services/authAPI";
import { useUIStore } from "@/stores";

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    currentSession()
      .then(setSession)
      .catch((error: unknown) => console.error("Couldn't read the saved session", error))
      .finally(() => setLoading(false));

    return onSessionChange(setSession);
  }, []);

  const logOut = async () => {
    try {
      await signOut();
    } catch (error) {
      console.error("Log out failed", error);
      useUIStore.getState().setNotice({ message: STRINGS.notices.signOutFailed });
    }
  };

  return (
    <AuthContext.Provider value={{ user: session?.user ?? null, session, loading, signOut: logOut }}>
      {children}
    </AuthContext.Provider>
  );
}
