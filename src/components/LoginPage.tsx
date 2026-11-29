import { useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { AuthLayout, AuthMessage, AUTH_INPUT, AUTH_LABEL, AUTH_PRIMARY_BUTTON } from "@/components/AuthLayout";
import { STRINGS, t } from "@/i18n/strings";

import { supabase } from "@/lib/supabase";
import { useAuth } from "@/hooks/useAuth";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";


export default function LoginPage() {
  // "Create account" links arrive with ?mode=signup.
  const [searchParams] = useSearchParams();
  const [mode, setMode] = useState<"login" | "signup" | "reset">(
    searchParams.get("mode") === "signup" ? "signup" : "login",
  );
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");

  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState<"success" | "error">("success");
  const [loading, setLoading] = useState(false);

  const { user } = useAuth();
  const navigate = useNavigate();

  useEffect(() => {
    if (user) navigate("/");
  }, [user, navigate]);

  const heading = STRINGS.auth.headings[mode];
  const subheading = STRINGS.auth.subheadings[mode];

  const canSubmit = useMemo(() => {
    if (mode === "login") return email.length > 0 && password.length > 0;
    if (mode === "signup")
      return email.length > 0 && password.length > 0 && displayName.length > 0;
    return email.length > 0;
  }, [mode, email, password, displayName]);

  const toggleMode = () => {
    setMode((m) => (m === "login" ? "signup" : "login"));
    setMessage("");
  };

  const handleSignUp = async () => {
    setLoading(true);
    setMessage("");
    const { error } = await supabase.auth.signUp({
      email,
      password,
      options: { data: { displayName } },
    });
    setLoading(false);

    if (error) {
      setMessageType("error");
      setMessage(t(STRINGS.auth.errorDetail, { message: error.message }));
    } else {
      setMessageType("success");
      setMessage(STRINGS.auth.accountCreated);
      setMode("login");
      setPassword("");
    }
  };
  
  const handleSignIn = async () => {
    setLoading(true);
    setMessage("");
    const { data, error } = await supabase.auth.signInWithPassword({
      email,
      password,
    });
    setLoading(false);

    if (error) {
      setMessageType("error");
      setMessage(t(STRINGS.auth.errorDetail, { message: error.message }));
    } else {
      const meta = (data.user?.user_metadata ?? {}) as { displayName?: string };
      const name = meta.displayName || data.user?.email || STRINGS.account.fallbackName;
      setMessageType("success");
      setMessage(t(STRINGS.auth.loggedInAs, { name }));
    }
  };

  const handleResetPassword = async () => {
    setLoading(true);
    setMessage("");
    const { error } = await supabase.auth.resetPasswordForEmail(email, {
      redirectTo: `https://miatafitment.com/reset-password`,
    });
    setLoading(false);

    if (error) {
      setMessageType("error");
      setMessage(t(STRINGS.auth.errorDetail, { message: error.message }));
    } else {
      setMessageType("success");
      setMessage(STRINGS.auth.resetEmailSent);
    }
  };

  const onSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (mode === "login") void handleSignIn();
    else if (mode === "signup") void handleSignUp();
    else void handleResetPassword();
  };


  return (
    <AuthLayout heading={heading} subheading={subheading}>

          <form onSubmit={onSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="email" className={AUTH_LABEL}>
                {STRINGS.auth.email}
              </Label>
              <Input
                id="email"
                className={AUTH_INPUT}
                type="email"
                autoComplete="email"
                autoFocus
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                disabled={loading}
              />
            </div>

            {mode === "signup" && (
              <div className="space-y-1.5">
                <Label htmlFor="displayName" className={AUTH_LABEL}>
                  {STRINGS.auth.displayName}
                </Label>
                <Input
                  id="displayName"
                  className={AUTH_INPUT}
                  autoComplete="name"
                  required
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  disabled={loading}
                />
              </div>
            )}

            {(mode === "login" || mode === "signup") && (
              <div className="space-y-1.5">
                <Label htmlFor="password" className={AUTH_LABEL}>
                  {STRINGS.auth.password}
                </Label>
                <Input
                  id="password"
                  className={AUTH_INPUT}
                  type="password"
                  autoComplete={
                    mode === "login" ? "current-password" : "new-password"
                  }
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  disabled={loading}
                />
              </div>
            )}

            <Button
              type="submit"
              className={`w-full ${AUTH_PRIMARY_BUTTON}`}
              disabled={loading || !canSubmit}
            >
              {STRINGS.auth.submit[mode]}
            </Button>

            <div className="space-y-1">
              {mode === "login" && (
                <Button
                  type="button"
                  variant="link"
                  className="h-auto w-full justify-start px-0 text-sm text-muted-foreground"
                  disabled={loading}
                  onClick={() => {
                    setMode("reset");
                    setMessage("");
                  }}
                >
                  {STRINGS.auth.forgotPassword}
                </Button>
              )}

              <Button
                type="button"
                variant="link"
                className="h-auto w-full justify-start px-0 text-sm text-muted-foreground"
                disabled={loading}
                onClick={toggleMode}
              >
                {mode === "login"
                  ? STRINGS.auth.needAccount
                  : STRINGS.auth.haveAccount}
              </Button>

              {mode === "reset" && (
                <Button
                  type="button"
                  variant="link"
                  className="h-auto w-full justify-start px-0 text-sm text-muted-foreground"
                  disabled={loading}
                  onClick={() => {
                    setMode("login");
                    setMessage("");
                  }}
                >
                  {STRINGS.auth.backToSignIn}
                </Button>
              )}
            </div>

            <AuthMessage message={message} type={messageType} />
          </form>
    </AuthLayout>
  );
}
