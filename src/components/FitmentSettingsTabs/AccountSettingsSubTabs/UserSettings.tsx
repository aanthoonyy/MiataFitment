import * as React from "react";
import { Checkbox } from "@/components/ui/checkbox";
import { SettingsCard } from "@/components/ui/settings-card";
import { useAuth } from "@/hooks/useAuth";
import { useUserSettingsStore } from "@/stores/userSettingsStore";
import { useUIStore } from "@/stores";
import { STRINGS } from "@/i18n/strings";

export default function UserSettings() {
  const { user } = useAuth();

  const metric = useUserSettingsStore((s) => s.metric);
  const loading = useUserSettingsStore((s) => s.loading);
  const saving = useUserSettingsStore((s) => s.saving);
  const setMetric = useUserSettingsStore((s) => s.setMetric);
  const fetchSettings = useUserSettingsStore((s) => s.fetchSettings);
  const showRake = useUIStore((s) => s.showRake);
  const setShowRake = useUIStore((s) => s.setShowRake);
  const showGround = useUIStore((s) => s.showGround);
  const setShowGround = useUIStore((s) => s.setShowGround);
  const showBubbles = useUIStore((s) => s.showBubbles);
  const setShowBubbles = useUIStore((s) => s.setShowBubbles);

  React.useEffect(() => {
    if (user?.id) {
      fetchSettings(user.id);
    }
  }, [user?.id, fetchSettings]);

  const handleMetricChange = (checked: boolean) => {
    setMetric(checked, user?.id);
  };

  return (
    <SettingsCard title={STRINGS.account.settingsTitle}>
      <div className="flex items-center justify-between gap-3">
        <div>
          <div className="text-sm font-medium">{STRINGS.account.metricUnits}</div>
          <div className="text-xs text-muted-foreground">
            {STRINGS.account.metricBlurb}
          </div>
        </div>

        <Checkbox
          checked={metric}
          disabled={loading || saving}
          onCheckedChange={(v) => handleMetricChange(Boolean(v))}
        />
      </div>

      <div className="mt-4 flex items-center justify-between gap-3">
        <div>
          <div className="text-sm font-medium">{STRINGS.account.showRake}</div>
          <div className="text-xs text-muted-foreground">
            {STRINGS.account.showRakeBlurb}
          </div>
        </div>

        <Checkbox
          checked={showRake}
          onCheckedChange={(v) => setShowRake(Boolean(v))}
        />
      </div>

      <div className="mt-4 flex items-center justify-between gap-3">
        <div>
          <div className="text-sm font-medium">{STRINGS.account.showGround}</div>
          <div className="text-xs text-muted-foreground">
            {STRINGS.account.showGroundBlurb}
          </div>
        </div>

        <Checkbox
          checked={showGround}
          onCheckedChange={(v) => setShowGround(Boolean(v))}
        />
      </div>

      <div className="mt-4 flex items-center justify-between gap-3">
        <div>
          <div className="text-sm font-medium">{STRINGS.account.showBubbles}</div>
          <div className="text-xs text-muted-foreground">
            {STRINGS.account.showBubblesBlurb}
          </div>
        </div>

        <Checkbox
          checked={showBubbles}
          onCheckedChange={(v) => setShowBubbles(Boolean(v))}
        />
      </div>
    </SettingsCard>
  );
}
