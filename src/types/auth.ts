import type { Session, User } from "@supabase/supabase-js";

export interface AuthContextType {
  user: User | null;
  session: Session | null;
  loading: boolean;
  signOut: () => Promise<void>;
}

export type LoginMode = "login" | "signup" | "reset";

export interface AuthStatus {
  type: "success" | "error";
  text: string;
}

export type RecoveryLinkState = { phase: "checking" } | { phase: "valid" } | { phase: "invalid"; reason: string };
