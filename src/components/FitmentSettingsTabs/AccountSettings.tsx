import React from "react";
import { Link as RouterLink } from "react-router-dom";
import type { User } from "@supabase/supabase-js";

import { Button } from "@/components/ui/button";
import { SettingsCard } from "@/components/ui/settings-card";
import { useAuth } from "@/hooks/useAuth";
import { STRINGS, t } from "@/i18n/strings";
import { Garage } from "./AccountSettingsSubTabs/Garage";
import UserSettings from "./AccountSettingsSubTabs/UserSettings";

interface AccountSettingsProps {
  user: User | null;
}

// Garage tab: the guest note sits here because saved configs are what it's about.
export const GarageSettings: React.FC<AccountSettingsProps> = ({ user }) => (
  <div className="space-y-4">
    {user ? null : <GuestNotice />}
    <Garage userId={user?.id ?? null} />
  </div>
);

// Settings tab: who is signed in, then preferences.
export const PreferenceSettings: React.FC<AccountSettingsProps> = ({ user }) => (
  <div className="space-y-4">
    {user ? <SignedInCard user={user} /> : <SignedOutCard />}
    <UserSettings />
  </div>
);

function displayNameOf(user: User) {
  const metadataName = user.user_metadata?.displayName;
  return (
    (typeof metadataName === "string" ? metadataName : undefined) ||
    user.email ||
    STRINGS.account.fallbackName
  );
}

const SignedInCard = ({ user }: { user: User }) => {
  const { signOut } = useAuth();

  return (
    <SettingsCard title={STRINGS.account.title}>
      <div className="flex items-center justify-between gap-3">
        <p className="min-w-0 truncate text-sm">
          {t(STRINGS.account.signedInAs, { name: displayNameOf(user) })}
        </p>
        <Button size="sm" variant="outline" className="shrink-0 rounded-full" onClick={() => void signOut()}>
          {STRINGS.account.logout}
        </Button>
      </div>
    </SettingsCard>
  );
};

const AuthButtons = () => (
  <div className="flex gap-2">
    <Button asChild size="sm" className="aero-gloss rounded-full font-bold">
      <RouterLink to="/login?mode=signup">{STRINGS.account.createAccount}</RouterLink>
    </Button>
    <Button asChild size="sm" variant="outline" className="rounded-full">
      <RouterLink to="/login">{STRINGS.account.signIn}</RouterLink>
    </Button>
  </div>
);

const SignedOutCard = () => (
  <SettingsCard title={STRINGS.account.title}>
    <p className="mb-3 text-sm text-muted-foreground">{STRINGS.account.signedOut}</p>
    <AuthButtons />
  </SettingsCard>
);

// Signed-out visitors keep everything in this browser; say so, and offer the fix.
const GuestNotice = () => (
  <div className="rounded-2xl border border-white/90 bg-gradient-to-b from-white/90 to-sky/60 p-4 shadow-[0_2px_8px_-2px_rgba(19,64,95,0.15)]">
    <p className="text-sm font-semibold text-ink">{STRINGS.account.guestNoticeTitle}</p>
    <p className="mt-1 text-xs text-muted-foreground">{STRINGS.account.guestNotice}</p>
    <div className="mt-3">
      <AuthButtons />
    </div>
  </div>
);
