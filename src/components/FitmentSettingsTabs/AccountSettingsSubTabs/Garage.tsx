import * as React from "react";
import { Separator } from "@/components/ui/separator";
import type { GarageProps } from "@/types/garage";
import {
  useGarageStore,
  selectIsAtLimit,
  selectCanSaveName,
  selectNameTaken,
  selectSaveHelperText,
  MIN_CONFIG_NAME_LENGTH,
} from "@/stores/garageStore";
import { currentFitment, useFitmentStore } from "@/stores/fitmentStore";
import { SettingsCard } from "@/components/ui/settings-card";
import { STRINGS, t } from "@/i18n/strings";
import { ConfigList } from "./GarageConfigList";
import { EmptyState } from "./GarageEmptyState";
import { SaveConfigRow } from "./GarageSaveConfigRow";
import { readFitmentConfig } from "@/utils/fitmentConfig";
import { replaceBuild } from "@/stores/replaceBuild";

export const Garage: React.FC<GarageProps> = ({ userId }) => {
  const loadConfig = useFitmentStore((s) => s.loadConfig);

  const configs = useGarageStore((s) => s.configs);
  const saving = useGarageStore((s) => s.saving);
  const saveName = useGarageStore((s) => s.saveName);
  const saveOpen = useGarageStore((s) => s.saveDialogOpen);
  const setSaveName = useGarageStore((s) => s.setSaveName);
  const setSaveOpen = useGarageStore((s) => s.setSaveDialogOpen);
  const maxSaves = useGarageStore((s) => s.maxSaves);
  const fetchConfigs = useGarageStore((s) => s.fetchConfigs);
  const saveConfig = useGarageStore((s) => s.saveConfig);
  const overwriteConfig = useGarageStore((s) => s.overwriteConfig);
  const deleteConfig = useGarageStore((s) => s.deleteConfig);

  const isAtLimit = useGarageStore(selectIsAtLimit);
  const canSaveName = useGarageStore(selectCanSaveName);
  const nameTaken = useGarageStore(selectNameTaken);
  const saveHelperText = useGarageStore(selectSaveHelperText);

  React.useEffect(() => {
    void fetchConfigs(userId);
  }, [userId, fetchConfigs]);

  const handleSave = async () => {
    await saveConfig(userId, saveName, currentFitment());
  };

  const handleLoad = (id: string) => {
    const row = configs.find((c) => c.id === id);
    if (!row) return;

    replaceBuild(t(STRINGS.notices.loadedBuild, { name: row.name }), () => loadConfig(readFitmentConfig(row.payload)));
  };

  const handleOverwriteByName = async () => {
    const name = saveName.trim();
    if (!name || name.length < MIN_CONFIG_NAME_LENGTH) return;

    const existing = configs.find((c) => c.name.toLowerCase() === name.toLowerCase());
    if (!existing) return;

    await overwriteConfig(existing.id, currentFitment());
  };

  return (
    <SettingsCard
      title={STRINGS.garage.title}
      action={
        <span className="text-xs text-muted-foreground">
          {t(STRINGS.garage.usage, { count: configs.length, maxSaves })}
        </span>
      }
    >
      <p className="mb-3 text-sm text-muted-foreground">{t(STRINGS.garage.blurb, { maxSaves })}</p>

      <SaveConfigRow
        saveName={saveName}
        setSaveName={setSaveName}
        helperText={saveHelperText}
        canSave={canSaveName && !saving}
        nameTaken={nameTaken}
        isAtLimit={isAtLimit}
        saveOpen={saveOpen}
        setSaveOpen={setSaveOpen}
        onSave={() => void handleSave()}
        onOverwrite={() => void handleOverwriteByName()}
      />

      <Separator className="my-4" />

      {configs.length === 0 ? (
        <EmptyState />
      ) : (
        <ConfigList configs={configs} onLoad={handleLoad} onDelete={(id) => void deleteConfig(id)} />
      )}
    </SettingsCard>
  );
};
