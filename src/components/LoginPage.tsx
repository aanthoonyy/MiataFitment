import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";

import { AuthField } from "@/components/AuthField";
import { AuthLayout, AuthMessage, AUTH_PRIMARY_BUTTON } from "@/components/AuthLayout";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/hooks/useAuth";
import { useAuthAction } from "@/hooks/useAuthAction";
import { STRINGS, t } from "@/i18n/strings";
import { sendPasswordReset, signIn, signUp } from "@/services/authAPI";
import { displayNameOf } from "@/utils/displayName";

type Mode = "login" | "signup" | "reset";

interface ModeLinkProps {
  label: string;
  disabled: boolean;
  onClick: () => void;
}

function ModeLink({ label, disabled, onClick }: ModeLinkProps) {
  return (
    <Button
      type="button"
      variant="link"
      className="h-auto w-full justify-start px-0 text-sm text-muted-foreground"
      disabled={disabled}
      onClick={onClick}
    >
      {label}
    </Button>
  );
}

export function LoginPage() {
  // "Create account" links arrive with ?mode=signup.
  const [searchParams] = useSearchParams();
  const [mode, setMode] = useState<Mode>(searchParams.get("mode") === "signup" ? "signup" : "login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const { status, loading, run, clearStatus } = useAuthAction();

  const { user } = useAuth();
  const navigate = useNavigate();

  // Signing in arrives from Supabase, whichever tab or form it happened in.
  useEffect(() => {
    if (user) navigate("/");
  }, [user, navigate]);

  const needsPassword = mode !== "reset";
  const needsName = mode === "signup";
  const canSubmit = Boolean(email && (password || !needsPassword) && (displayName || !needsName));

  const switchTo = (next: Mode) => {
    setMode(next);
    clearStatus();
  };

  const createAccount = async () => {
    const isCreated = await run(async () => {
      await signUp(email, password, displayName);
      return STRINGS.auth.accountCreated;
    });
    if (!isCreated) return;
    setMode("login");
    setPassword("");
  };

  const submitters: Record<Mode, () => Promise<unknown>> = {
    login: () => run(async () => t(STRINGS.auth.loggedInAs, { name: displayNameOf(await signIn(email, password)) })),
    signup: createAccount,
    reset: () =>
      run(async () => {
        await sendPasswordReset(email);
        return STRINGS.auth.resetEmailSent;
      }),
  };

  const handleSubmit = (event: React.FormEvent) => {
    event.preventDefault();
    void submitters[mode]();
  };

  return (
    <AuthLayout heading={STRINGS.auth.headings[mode]} subheading={STRINGS.auth.subheadings[mode]}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <AuthField
          id="email"
          label={STRINGS.auth.email}
          type="email"
          autoComplete="email"
          autoFocus
          value={email}
          onChange={setEmail}
          disabled={loading}
        />

        {needsName ? (
          <AuthField
            id="displayName"
            label={STRINGS.auth.displayName}
            autoComplete="name"
            value={displayName}
            onChange={setDisplayName}
            disabled={loading}
          />
        ) : null}

        {needsPassword ? (
          <AuthField
            id="password"
            label={STRINGS.auth.password}
            type="password"
            autoComplete={mode === "login" ? "current-password" : "new-password"}
            value={password}
            onChange={setPassword}
            disabled={loading}
          />
        ) : null}

        <Button type="submit" className={`w-full ${AUTH_PRIMARY_BUTTON}`} disabled={loading || !canSubmit}>
          {STRINGS.auth.submit[mode]}
        </Button>

        <div className="space-y-1">
          {mode === "login" ? (
            <ModeLink label={STRINGS.auth.forgotPassword} disabled={loading} onClick={() => switchTo("reset")} />
          ) : null}

          <ModeLink
            label={mode === "login" ? STRINGS.auth.needAccount : STRINGS.auth.haveAccount}
            disabled={loading}
            onClick={() => switchTo(mode === "login" ? "signup" : "login")}
          />

          {mode === "reset" ? (
            <ModeLink label={STRINGS.auth.backToSignIn} disabled={loading} onClick={() => switchTo("login")} />
          ) : null}
        </div>

        <AuthMessage message={status?.text ?? ""} type={status?.type ?? "success"} />
      </form>
    </AuthLayout>
  );
}
