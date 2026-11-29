import { useEffect } from "react";

import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useAuth } from "@/hooks/useAuth";
import { useUIStore } from "@/stores";
import type { SettingsTab } from "@/types/stores";
import { STRINGS } from "@/i18n/strings";
import { useUserSettingsStore } from "@/stores/userSettingsStore";

import AlignmentSettings from "@/components/FitmentSettingsTabs/AlignmentSettings";
import WheelSettings from "@/components/FitmentSettingsTabs/WheelSettings";
import TireSettings from "@/components/FitmentSettingsTabs/TireSettings";
import CarSelectionSettings from "@/components/FitmentSettingsTabs/CarSelectionSettings";
import AccountSettings from "@/components/FitmentSettingsTabs/AccountSettings";

const TABS: readonly { value: SettingsTab; label: string }[] = [
  { value: "alignment", label: STRINGS.settings.tabs.alignment },
  { value: "wheels", label: STRINGS.settings.tabs.wheels },
  { value: "tires", label: STRINGS.settings.tabs.tires },
  { value: "car", label: STRINGS.settings.tabs.car },
  { value: "account", label: STRINGS.settings.tabs.account },
];

const FitmentSettings = () => {
  const activeTab = useUIStore((state) => state.activeTab);
  const setActiveTab = useUIStore((state) => state.setActiveTab);

  const { user } = useAuth();

  // Hydrate unit preferences once the user is known, so the Alignment tab
  // renders the right units without needing a visit to the Account tab.
  const fetchUserSettings = useUserSettingsStore((state) => state.fetchSettings);
  useEffect(() => {
    if (user?.id) fetchUserSettings(user.id);
  }, [user?.id, fetchUserSettings]);

  return (
    <div className="flex h-full flex-col">
      <Tabs
        value={activeTab}
        onValueChange={(value) => setActiveTab(value as SettingsTab)}
        className="flex flex-1 flex-col overflow-hidden"
      >
        <div className="shrink-0 px-3 pt-3">
          <TabsList className="tabs-scroll h-auto w-full justify-start gap-1 overflow-x-auto rounded-full border border-white/80 bg-sky/50 p-1 shadow-inner">
            {TABS.map((tab) => (
              <TabsTrigger
                key={tab.value}
                value={tab.value}
                className="shrink-0 rounded-full px-3 py-1.5 text-[13px] font-semibold text-ink/70 hover:text-ink data-[state=active]:bg-white data-[state=active]:text-brand-darker data-[state=active]:shadow-[0_1px_4px_rgba(19,64,95,0.25),inset_0_-2px_0_rgba(30,155,232,0.25)]"
              >
                {tab.label}
              </TabsTrigger>
            ))}
          </TabsList>
        </div>

        <div className="flex-1 overflow-y-auto">
          <div className="p-3">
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

            <TabsContent value="account" className="mt-0">
              <AccountSettings user={user} />
            </TabsContent>
          </div>
        </div>
      </Tabs>
    </div>
  );
};

export default FitmentSettings;
