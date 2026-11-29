import { useEffect, useMemo, useState } from "react";
import { useNavigate, Link, useSearchParams } from "react-router-dom";
import { STRINGS, t } from "@/i18n/strings";

import { supabase } from "@/lib/supabase";
import { useAuth } from "@/hooks/useAuth";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";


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

  const panel =
    "rounded-xl bg-zinc-50 p-6 shadow-sm shadow-black/10";
  const label = "text-xs text-muted-foreground";
  const input = "h-9";
  const primaryBtn =
    "aero-gloss rounded-full font-bold";

  return (
    <div className="min-h-screen flex flex-col bg-white">
      <header className="w-full border-b border-white/60 aero-gloss">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4">
          <Link to="/" className="inline-flex items-center gap-2">
            <img
              src="/faviconNoBG.png"
              alt={STRINGS.brand.logoAlt}
              className="h-10 w-auto"
            />
          </Link>
        </div>
      </header>

      <main className="flex-1 mx-auto w-full max-w-md px-4 pt-16 md:pt-24">
        <div className={panel}>
          {/* Card header row */}
          <div className="flex items-start justify-between gap-4">
            <div className="space-y-1">
              <h1 className="text-xl font-semibold tracking-tight">{heading}</h1>
              <p className="text-sm text-muted-foreground">{subheading}</p>
            </div>

            {/* Brand icon only */}
            <img
              src="/faviconNoBG.png"
              alt={STRINGS.brand.name}
              className="h-8 w-auto opacity-95"
            />
          </div>

          <Separator className="my-4" />

          <form onSubmit={onSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="email" className={label}>
                {STRINGS.auth.email}
              </Label>
              <Input
                id="email"
                className={input}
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
                <Label htmlFor="displayName" className={label}>
                  {STRINGS.auth.displayName}
                </Label>
                <Input
                  id="displayName"
                  className={input}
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
                <Label htmlFor="password" className={label}>
                  {STRINGS.auth.password}
                </Label>
                <Input
                  id="password"
                  className={input}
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
              className={`w-full ${primaryBtn}`}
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

            {message && (
              <Alert variant={messageType === "error" ? "destructive" : "default"}>
                <AlertTitle>
                  {messageType === "error" ? STRINGS.common.error : STRINGS.common.success}
                </AlertTitle>
                <AlertDescription>{message}</AlertDescription>
              </Alert>
            )}
          </form>
        </div>
      </main>

      {/* Sticky footer (pushed down by flex-1 main) */}
    </div>
  );
}
