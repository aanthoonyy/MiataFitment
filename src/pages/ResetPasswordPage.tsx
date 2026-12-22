import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { AuthField } from "@/components/AuthField";
import { AuthLayout, AuthMessage, AUTH_PRIMARY_BUTTON } from "@/components/AuthLayout";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/useAuth";
import { useAuthAction } from "@/hooks/useAuthAction";
import { STRINGS } from "@/i18n/strings";
import {
  currentSession,
  OPENED_FROM_RECOVERY_LINK,
  redeemEmailCode,
  signOut,
  updatePassword,
} from "@/services/authAPI";

// Supabase enforces a six character minimum; checked here too so the user
// finds out before the round trip.
const MIN_PASSWORD_LENGTH = 6;

// Long enough to read the success message before the redirect fires.
const REDIRECT_DELAY_MS = 1200;

type LinkState = { phase: "checking" } | { phase: "valid" } | { phase: "invalid"; reason: string };

async function redeemCodeInUrl(): Promise<void> {
  const url = new URL(window.location.href);
  const code = url.searchParams.get("code");
  if (!code) return;

  await redeemEmailCode(code);
  // The code only works once, so a refresh must not send it again.
  url.searchParams.delete("code");
  window.history.replaceState({}, "", url.toString());
}

/** Whether the emailed link that opened this page has produced a session to change the password with. */
function useRecoveryLink(): LinkState {
  const [link, setLink] = useState<LinkState>({ phase: "checking" });
  const { session, loading } = useAuth();

  // A failure needs no message of its own: without a session the link reads as expired.
  useEffect(() => {
    redeemCodeInUrl().catch((error: unknown) => console.warn("Couldn't redeem the reset link", error));
  }, []);

  // Runs again when redeeming the link brings the session in.
  useEffect(() => {
    if (loading) return;

    const check = async (): Promise<LinkState> => {
      if (!OPENED_FROM_RECOVERY_LINK) return { phase: "invalid", reason: STRINGS.resetPassword.invalidSession };
      if (session ?? (await currentSession())) return { phase: "valid" };
      return { phase: "invalid", reason: STRINGS.resetPassword.expiredLink };
    };

    check()
      .catch((): LinkState => ({ phase: "invalid", reason: STRINGS.resetPassword.expiredLink }))
      .then(setLink, () => undefined);
  }, [loading, session]);

  return link;
}

function InvalidLink({ reason }: { reason: string }) {
  const navigate = useNavigate();

  return (
    <div className="space-y-4">
      <Alert variant="destructive">
        <AlertTitle>{STRINGS.resetPassword.invalidLinkTitle}</AlertTitle>
        <AlertDescription>{reason}</AlertDescription>
      </Alert>

      <Button className={`w-full ${AUTH_PRIMARY_BUTTON}`} onClick={() => navigate("/login")}>
        {STRINGS.resetPassword.backToLogin}
      </Button>
    </div>
  );
}

function NewPasswordForm() {
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const { status, loading, run } = useAuthAction();
  const navigate = useNavigate();

  const isMismatched = confirmPassword.length > 0 && password !== confirmPassword;
  const canSubmit = password.length >= MIN_PASSWORD_LENGTH && password === confirmPassword;

  const leaveForLogin = async () => {
    // The recovery session has done its job; signing in with the new password proves it works.
    await signOut().catch((error: unknown) => console.warn("Couldn't end the recovery session", error));
    navigate("/login");
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!canSubmit) return;
    const isUpdated = await run(async () => {
      await updatePassword(password);
      return STRINGS.resetPassword.updated;
    });
    if (isUpdated) window.setTimeout(() => void leaveForLogin(), REDIRECT_DELAY_MS);
  };

  return (
    <form onSubmit={(event) => void handleSubmit(event)} className="space-y-4">
      <AuthField
        id="password"
        label={STRINGS.resetPassword.newPassword}
        type="password"
        autoComplete="new-password"
        autoFocus
        minLength={MIN_PASSWORD_LENGTH}
        value={password}
        onChange={setPassword}
        disabled={loading}
        placeholder={STRINGS.resetPassword.newPasswordPlaceholder}
      />

      <div className="space-y-1.5">
        <AuthField
          id="confirmPassword"
          label={STRINGS.resetPassword.confirmPassword}
          type="password"
          autoComplete="new-password"
          minLength={MIN_PASSWORD_LENGTH}
          value={confirmPassword}
          onChange={setConfirmPassword}
          disabled={loading}
          placeholder={STRINGS.resetPassword.confirmPlaceholder}
        />
        {isMismatched ? <p className="text-xs text-red-500">{STRINGS.resetPassword.mismatchInline}</p> : null}
      </div>

      <Button type="submit" className={`w-full ${AUTH_PRIMARY_BUTTON}`} disabled={loading || !canSubmit}>
        {loading ? STRINGS.resetPassword.updating : STRINGS.resetPassword.update}
      </Button>

      <AuthMessage message={status?.text ?? ""} type={status?.type ?? "success"} />
    </form>
  );
}

function ResetPasswordContent() {
  const link = useRecoveryLink();

  switch (link.phase) {
    case "checking":
      return <div className="text-center py-8 text-muted-foreground">{STRINGS.resetPassword.verifying}</div>;
    case "invalid":
      return <InvalidLink reason={link.reason} />;
    case "valid":
      return <NewPasswordForm />;
  }
}

export function ResetPasswordPage() {
  return (
    <AuthLayout heading={STRINGS.resetPassword.title} subheading={STRINGS.resetPassword.blurb}>
      <ResetPasswordContent />
    </AuthLayout>
  );
}
