import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { AuthLayout, AuthMessage, AUTH_INPUT, AUTH_LABEL, AUTH_PRIMARY_BUTTON } from "@/components/AuthLayout";
import { STRINGS, t } from "@/i18n/strings";

import { supabase } from "@/lib/supabase";
import { useAuth } from "@/hooks/useAuth";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";


type MsgType = "success" | "error";

function isRecoveryUrl(): boolean {
  const url = new URL(window.location.href);

  // Newer PKCE flow: /reset-password?code=...
  const hasCode = !!url.searchParams.get("code");

  // Some setups include type=recovery
  const hasRecoveryType = url.searchParams.get("type") === "recovery";

  // Older/hash flow: #access_token=...&type=recovery
  const hash = window.location.hash ?? "";
  const hasHashAccessToken = hash.includes("access_token=");
  const hashHasRecoveryType = hash.includes("type=recovery");

  return (
    hasCode || hasRecoveryType || hasHashAccessToken || hashHasRecoveryType
  );
}

// Supabase enforces a six character minimum; checked here too so the user
// finds out before the round trip.
const MIN_PASSWORD_LENGTH = 6;

// Long enough to read the success message before the redirect fires.
const REDIRECT_DELAY_MS = 1200;

export default function ResetPasswordPage() {
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState<MsgType>("success");

  const [loading, setLoading] = useState(false);

  const [checkingSession, setCheckingSession] = useState(true);
  const [isValidSession, setIsValidSession] = useState(false);

  const navigate = useNavigate();
  const { session: authSession, loading: authLoading } = useAuth();

  const cameFromRecovery = useMemo(() => {
    // Compute once on mount
    return isRecoveryUrl();
  }, []);

  // 1) If we have a ?code=... link, exchange it for a session
  useEffect(() => {
    const exchangeIfNeeded = async () => {
      try {
        const url = new URL(window.location.href);
        const code = url.searchParams.get("code");
        if (!code) return;

        const { error } = await supabase.auth.exchangeCodeForSession(code);
        if (error) {
          setMessageType("error");
          setMessage(
            STRINGS.resetPassword.expiredLink,
          );
          return;
        }

        // Remove code from the URL so refreshes don't re-exchange
        url.searchParams.delete("code");
        window.history.replaceState({}, "", url.toString());
      } catch {
        setMessageType("error");
        setMessage(STRINGS.resetPassword.expiredLink);
      }
    };

    exchangeIfNeeded();
  }, []);

  // 2) Validate session AFTER auth has initialized (and after exchange)
  useEffect(() => {
    if (authLoading) return;

    const validate = async () => {
      // If user didn't come from a recovery URL, don't allow reset
      if (!cameFromRecovery) {
        setIsValidSession(false);
        setMessageType("error");
        setMessage(STRINGS.resetPassword.invalidSession);
        setCheckingSession(false);
        return;
      }

      // Prefer provider session, but also double-check directly
      const session =
        authSession ?? (await supabase.auth.getSession()).data.session;

      if (session) {
        setIsValidSession(true);
      } else {
        setIsValidSession(false);
        setMessageType("error");
        setMessage(STRINGS.resetPassword.expiredLink);
      }

      setCheckingSession(false);
    };

    validate();
  }, [authLoading, authSession, cameFromRecovery]);

  const canSubmit = password.length >= MIN_PASSWORD_LENGTH && password === confirmPassword;

  const handleUpdatePassword = async (e: React.FormEvent) => {
    e.preventDefault();

    if (password !== confirmPassword) {
      setMessageType("error");
      setMessage(STRINGS.resetPassword.mismatch);
      return;
    }

    if (password.length < MIN_PASSWORD_LENGTH) {
      setMessageType("error");
      setMessage(STRINGS.resetPassword.tooShort);
      return;
    }

    setLoading(true);
    setMessage("");

    const { error } = await supabase.auth.updateUser({ password });

    setLoading(false);

    if (error) {
      setMessageType("error");
      setMessage(t(STRINGS.auth.errorDetail, { message: error.message }));
      return;
    }

    setMessageType("success");
    setMessage(STRINGS.resetPassword.updated);

    // For safety, sign out the recovery session and return to login
    setTimeout(async () => {
      await supabase.auth.signOut();
      navigate("/login");
    }, REDIRECT_DELAY_MS);
  };


  return (
    <AuthLayout heading={STRINGS.resetPassword.title} subheading={STRINGS.resetPassword.blurb}>

          {checkingSession ? (
            <div className="text-center py-8 text-muted-foreground">
              {STRINGS.resetPassword.verifying}
            </div>
          ) : !isValidSession ? (
            <div className="space-y-4">
              <Alert variant="destructive">
                <AlertTitle>{STRINGS.resetPassword.invalidLinkTitle}</AlertTitle>
                <AlertDescription>
                  {message ||
                    STRINGS.resetPassword.invalidLink}
                </AlertDescription>
              </Alert>

              <Button
                className={`w-full ${AUTH_PRIMARY_BUTTON}`}
                onClick={() => navigate("/login")}
              >
                Back to Login
              </Button>
            </div>
          ) : (
            <form onSubmit={handleUpdatePassword} className="space-y-4">
              <div className="space-y-1.5">
                <Label htmlFor="password" className={AUTH_LABEL}>
                  New Password
                </Label>
                <Input
                  id="password"
                  className={AUTH_INPUT}
                  type="password"
                  autoComplete="new-password"
                  autoFocus
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  disabled={loading}
                  placeholder={STRINGS.resetPassword.newPasswordPlaceholder}
                />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="confirmPassword" className={AUTH_LABEL}>
                  Confirm New Password
                </Label>
                <Input
                  id="confirmPassword"
                  className={AUTH_INPUT}
                  type="password"
                  autoComplete="new-password"
                  required
                  minLength={6}
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  disabled={loading}
                  placeholder={STRINGS.resetPassword.confirmPlaceholder}
                />
                {confirmPassword.length > 0 && password !== confirmPassword && (
                  <p className="text-xs text-red-500">{STRINGS.resetPassword.mismatchInline}</p>
                )}
              </div>

              <Button
                type="submit"
                className={`w-full ${AUTH_PRIMARY_BUTTON}`}
                disabled={loading || !canSubmit}
              >
                {loading ? STRINGS.resetPassword.updating : STRINGS.resetPassword.update}
              </Button>

              <AuthMessage message={message} type={messageType} />
            </form>
          )}
    </AuthLayout>
  );
}
