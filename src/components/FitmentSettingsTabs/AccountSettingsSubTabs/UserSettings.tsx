import { useId } from "react";

import { Checkbox } from "@/components/ui/checkbox";
import { SettingsCard } from "@/components/ui/settings-card";
import { useAuth } from "@/hooks/useAuth";
import { STRINGS } from "@/i18n/strings";
import { useUIStore } from "@/stores";
import { useUserSettingsStore } from "@/stores/userSettingsStore";

interface PreferenceToggleProps {
  label: string;
  blurb: string;
  checked: boolean;
  disabled?: boolean;
  onChange: (checked: boolean) => void;
}

function PreferenceToggle({ label, blurb, checked, disabled = false, onChange }: PreferenceToggleProps) {
  const id = useId();

  return (
    <div className="flex items-center justify-between gap-3">
      <div>
        <label htmlFor={id} className="block text-sm font-medium">
          {label}
        </label>
        <div className="text-xs text-muted-foreground">{blurb}</div>
      </div>

      <Checkbox id={id} checked={checked} disabled={disabled} onCheckedChange={(next) => onChange(next === true)} />
    </div>
  );
}

export function UserSettings() {
  const { user } = useAuth();

  const metric = useUserSettingsStore((s) => s.metric);
  const loading = useUserSettingsStore((s) => s.loading);
  const saving = useUserSettingsStore((s) => s.saving);
  const setMetric = useUserSettingsStore((s) => s.setMetric);
  const showRake = useUIStore((s) => s.showRake);
  const setShowRake = useUIStore((s) => s.setShowRake);
  const showGround = useUIStore((s) => s.showGround);
  const setShowGround = useUIStore((s) => s.setShowGround);
  const showBubbles = useUIStore((s) => s.showBubbles);
  const setShowBubbles = useUIStore((s) => s.setShowBubbles);

  return (
    <SettingsCard title={STRINGS.account.settingsTitle}>
      <div className="space-y-4">
        <PreferenceToggle
          label={STRINGS.account.metricUnits}
          blurb={STRINGS.account.metricBlurb}
          checked={metric}
          disabled={loading || saving}
          onChange={(next) => void setMetric(next, user?.id)}
        />
        <PreferenceToggle
          label={STRINGS.account.showRake}
          blurb={STRINGS.account.showRakeBlurb}
          checked={showRake}
          onChange={setShowRake}
        />
        <PreferenceToggle
          label={STRINGS.account.showGround}
          blurb={STRINGS.account.showGroundBlurb}
          checked={showGround}
          onChange={setShowGround}
        />
        <PreferenceToggle
          label={STRINGS.account.showBubbles}
          blurb={STRINGS.account.showBubblesBlurb}
          checked={showBubbles}
          onChange={setShowBubbles}
        />
      </div>
    </SettingsCard>
  );
}
