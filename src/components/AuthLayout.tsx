import { Link } from "react-router-dom";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Separator } from "@/components/ui/separator";
import { STRINGS } from "@/i18n/strings";
import type { AuthLayoutProps, AuthMessageProps } from "@/types/props/auth";

// Shared by the sign-in and reset-password pages.
export const AUTH_LABEL = "text-xs text-muted-foreground";
export const AUTH_INPUT = "h-9";
export const AUTH_PRIMARY_BUTTON = "aero-gloss rounded-full font-bold";

/** Brand header plus a centred card with a title row, for the account pages. */
export function AuthLayout({ heading, subheading, children }: AuthLayoutProps) {
  return (
    <div className="min-h-screen flex flex-col bg-white">
      <header className="w-full border-b border-white/60 aero-gloss">
        <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4">
          <Link to="/" className="inline-flex items-center gap-2">
            <img src="/faviconNoBG.webp" alt={STRINGS.brand.logoAlt} className="h-10 w-auto" />
          </Link>
        </div>
      </header>

      <main className="flex-1 mx-auto w-full max-w-md px-4 pt-16 md:pt-24">
        <div className="rounded-xl bg-zinc-50 p-6 shadow-sm shadow-black/10">
          <div className="flex items-start justify-between gap-4">
            <div className="space-y-1">
              <h1 className="text-xl font-semibold tracking-tight">{heading}</h1>
              <p className="text-sm text-muted-foreground">{subheading}</p>
            </div>
            <img src="/faviconNoBG.webp" alt={STRINGS.brand.name} className="h-8 w-auto opacity-95" />
          </div>

          <Separator className="my-4" />

          {children}
        </div>
      </main>
    </div>
  );
}

export function AuthMessage({ message, type }: AuthMessageProps) {
  if (!message) return null;
  return (
    <Alert variant={type === "error" ? "destructive" : "default"}>
      <AlertTitle>{type === "error" ? STRINGS.common.error : STRINGS.common.success}</AlertTitle>
      <AlertDescription>{message}</AlertDescription>
    </Alert>
  );
}
