import { useEffect } from "react";

import { Settings } from "lucide-react";

import { ErrorBoundary, PanelCrash } from "@/components/ErrorBoundary";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useAuth } from "@/hooks/useAuth";
import { useDragScroll } from "@/hooks/useDragScroll";
import { useUIStore } from "@/stores";
import type { SettingsTab } from "@/types/stores";
import { STRINGS } from "@/i18n/strings";
import { useUserSettingsStore } from "@/stores/userSettingsStore";

import AlignmentSettings from "@/components/FitmentSettingsTabs/AlignmentSettings";
import WheelSettings from "@/components/FitmentSettingsTabs/WheelSettings";
import TireSettings from "@/components/FitmentSettingsTabs/TireSettings";
import CarSelectionSettings from "@/components/FitmentSettingsTabs/CarSelectionSettings";
import { GarageSettings, PreferenceSettings } from "@/components/FitmentSettingsTabs/AccountSettings";

const TABS: readonly { value: SettingsTab; label: string }[] = [
  { value: "alignment", label: STRINGS.settings.tabs.alignment },
  { value: "wheels", label: STRINGS.settings.tabs.wheels },
  { value: "tires", label: STRINGS.settings.tabs.tires },
  { value: "car", label: STRINGS.settings.tabs.car },
  { value: "garage", label: STRINGS.settings.tabs.garage },
  { value: "settings", label: STRINGS.settings.tabs.settings },
];

const FitmentSettings = () => {
  const activeTab = useUIStore((state) => state.activeTab);
  const setActiveTab = useUIStore((state) => state.setActiveTab);

  const { user } = useAuth();

  // Tabs overflow on phones: drag or swipe the row, and keep the chosen tab in view.
  const tabRow = useDragScroll<HTMLDivElement>();
  useEffect(() => {
    tabRow.current
      ?.querySelector('[data-state="active"]')
      ?.scrollIntoView({ inline: "nearest", block: "nearest", behavior: "smooth" });
  }, [activeTab, tabRow]);

  // Hydrate unit preferences once the user is known, so the Alignment tab
  // renders the right units without needing a visit to the Account tab.
  const fetchUserSettings = useUserSettingsStore((state) => state.fetchSettings);
  useEffect(() => {
    if (user?.id) void fetchUserSettings(user.id);
  }, [user?.id, fetchUserSettings]);

  return (
    <div className="flex h-full flex-col">
      <Tabs
        value={activeTab}
        onValueChange={(value) => setActiveTab(value as SettingsTab)}
        className="flex flex-1 flex-col overflow-hidden"
      >
        <div className="shrink-0 px-3 pt-3">
          <div className="rounded-full border border-white/80 bg-sky/50 px-1 shadow-inner">
            <TabsList
              ref={tabRow}
              // Vertical padding lives inside the scroller so the active tab's shadow isn't clipped.
              className="tabs-scroll h-auto w-full cursor-grab justify-between gap-0 overflow-x-auto rounded-full bg-transparent px-0 py-1 active:cursor-grabbing"
            >
              {TABS.map((tab) => (
                <TabsTrigger
                  key={tab.value}
                  value={tab.value}
                  // Radix selects on press (and on the focus a press gives), which
                  // would pick a tab at the start of every drag. Skip the press and
                  // select on click instead; useDragScroll swallows clicks that were drags.
                  onMouseDown={(e) => e.preventDefault()}
                  onClick={() => setActiveTab(tab.value)}
                  className="shrink-0 rounded-full px-[7px] py-1.5 text-[13px] font-semibold text-ink/70 hover:text-ink data-[state=active]:bg-white data-[state=active]:text-brand-darker data-[state=active]:shadow-[0_1px_4px_rgba(19,64,95,0.25),inset_0_-2px_0_rgba(30,155,232,0.25)]"
                >
                  {/* A gear, so every tab fits and none is hidden past the edge. */}
                  {tab.value === "settings" ? <Settings className="h-4 w-4" aria-label={tab.label} /> : tab.label}
                </TabsTrigger>
              ))}
            </TabsList>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto">
          <div className="p-3">
            {/* Keyed by tab, so switching away from a broken one clears it. */}
            <ErrorBoundary key={activeTab} fallback={(retry) => <PanelCrash onRetry={retry} />}>
              <TabsContent value="alignment" className="mt-0 space-y-4">
                <AlignmentSettings />
              </TabsContent>

              <TabsContent value="wheels" className="mt-0 space-y-4">
                <WheelSettings />
              </TabsContent>

              <TabsContent value="tires" className="mt-0 space-y-4">
                <TireSettings />
              </TabsContent>

              <TabsContent value="car" className="mt-0">
                <CarSelectionSettings />
              </TabsContent>

              <TabsContent value="garage" className="mt-0">
                <GarageSettings user={user} />
              </TabsContent>

              <TabsContent value="settings" className="mt-0">
                <PreferenceSettings user={user} />
              </TabsContent>
            </ErrorBoundary>
          </div>
        </div>
      </Tabs>
    </div>
  );
};

export default FitmentSettings;
