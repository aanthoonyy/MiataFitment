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
  DEFAULT_MAX_SAVES,
} from "@/stores/garageStore";
import { useFitmentStore } from "@/stores/fitmentStore";
import { SettingsCard } from "@/components/ui/settings-card";
import { STRINGS, t } from "@/i18n/strings";
import { ConfigList } from "./GarageConfigList";
import { EmptyState } from "./GarageEmptyState";
import { SaveConfigRow } from "./GarageSaveConfigRow";
import { readFitmentConfig } from "@/utils/fitmentConfig";
import { replaceBuild } from "@/utils/replaceBuild";

export const Garage: React.FC<GarageProps> = ({ userId, maxSaves = DEFAULT_MAX_SAVES }) => {
  const loadConfig = useFitmentStore((s) => s.loadConfig);
  const model = useFitmentStore((s) => s.model);
  const settings = useFitmentStore((s) => s.settings);
  const appearance = useFitmentStore((s) => s.appearance);
  const wheelDesign = useFitmentStore((s) => s.wheelDesign);

  const configs = useGarageStore((s) => s.configs);
  const saving = useGarageStore((s) => s.saving);
  const saveName = useGarageStore((s) => s.saveName);
  const saveOpen = useGarageStore((s) => s.saveDialogOpen);
  const setSaveName = useGarageStore((s) => s.setSaveName);
  const setSaveOpen = useGarageStore((s) => s.setSaveDialogOpen);
  const setMaxSaves = useGarageStore((s) => s.setMaxSaves);
  const fetchConfigs = useGarageStore((s) => s.fetchConfigs);
  const saveConfig = useGarageStore((s) => s.saveConfig);
  const overwriteConfig = useGarageStore((s) => s.overwriteConfig);
  const deleteConfig = useGarageStore((s) => s.deleteConfig);

  const isAtLimit = useGarageStore(selectIsAtLimit);
  const canSaveName = useGarageStore(selectCanSaveName);
  const nameTaken = useGarageStore(selectNameTaken);
  const saveHelperText = useGarageStore(selectSaveHelperText);

  React.useEffect(() => {
    setMaxSaves(maxSaves);
  }, [maxSaves, setMaxSaves]);

  React.useEffect(() => {
    fetchConfigs(userId);
  }, [userId, fetchConfigs]);

  const handleSave = async () => {
    await saveConfig(userId, saveName, { model, settings, appearance, wheelDesign });
  };

  const handleLoad = (id: string) => {
    const row = configs.find((c) => c.id === id);
    if (!row) return;

    replaceBuild(t(STRINGS.notices.loadedBuild, { name: row.name }), () =>
      loadConfig(readFitmentConfig(row.payload)),
    );
  };

  const handleDelete = async (id: string) => {
    await deleteConfig(id);
  };

  const handleOverwriteByName = async () => {
    const name = saveName.trim();
    if (!name || name.length < MIN_CONFIG_NAME_LENGTH) return;

    const existing = configs.find(
      (c) => c.name.toLowerCase() === name.toLowerCase()
    );
    if (!existing) return;

    await overwriteConfig(existing.id, { model, settings, appearance, wheelDesign });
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
      <p className="mb-3 text-sm text-muted-foreground">
        {t(STRINGS.garage.blurb, { maxSaves })}
      </p>

      <SaveConfigRow
        saveName={saveName}
        setSaveName={setSaveName}
        helperText={saveHelperText}
        canSave={canSaveName && !saving}
        nameTaken={nameTaken}
        isAtLimit={isAtLimit}
        saveOpen={saveOpen}
        setSaveOpen={setSaveOpen}
        onSave={handleSave}
        onOverwrite={handleOverwriteByName}
      />

      <Separator className="my-4" />

      {configs.length === 0 ? (
        <EmptyState />
      ) : (
        <ConfigList
          configs={configs}
          onLoad={handleLoad}
          onDelete={handleDelete}
        />
      )}
    </SettingsCard>
  );
};
