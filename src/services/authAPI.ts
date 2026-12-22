import type { AuthChangeEvent, Session, User } from "@supabase/supabase-js";

import { supabase } from "@/lib/supabase";

export { OPENED_FROM_RECOVERY_LINK } from "@/lib/supabase";

// Where the emailed link lands. Supabase only accepts addresses on its allow list.
const PASSWORD_RESET_URL = "https://miatafitment.com/reset-password";

// Supabase hands failures back rather than throwing them. These throw instead, so
// a caller cannot carry on without noticing.

export async function signIn(email: string, password: string): Promise<User> {
  const { data, error } = await supabase.auth.signInWithPassword({ email, password });
  if (error) throw error;
  return data.user;
}

export async function signUp(email: string, password: string, displayName: string): Promise<void> {
  const { error } = await supabase.auth.signUp({ email, password, options: { data: { displayName } } });
  if (error) throw error;
}

export async function signOut(): Promise<void> {
  const { error } = await supabase.auth.signOut();
  if (error) throw error;
}

export async function sendPasswordReset(email: string): Promise<void> {
  const { error } = await supabase.auth.resetPasswordForEmail(email, { redirectTo: PASSWORD_RESET_URL });
  if (error) throw error;
}

export async function updatePassword(password: string): Promise<void> {
  const { error } = await supabase.auth.updateUser({ password });
  if (error) throw error;
}

/** Trades the one-time code in an emailed link for a session. */
export async function redeemEmailCode(code: string): Promise<void> {
  const { error } = await supabase.auth.exchangeCodeForSession(code);
  if (error) throw error;
}

export async function currentSession(): Promise<Session | null> {
  const { data, error } = await supabase.auth.getSession();
  if (error) throw error;
  return data.session;
}

/** Returns the function that stops listening. */
export function onSessionChange(listener: (session: Session | null) => void): () => void {
  const { data } = supabase.auth.onAuthStateChange((_event: AuthChangeEvent, session) => listener(session));
  return () => data.subscription.unsubscribe();
}
