import { useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { STRINGS, t } from "@/i18n/strings";
import type { SavedConfig } from "@/types/garage";
import { ConfigRow } from "./GarageConfigRow";

type ConfigListProps = {
  configs: SavedConfig[];

  onLoad: (id: string) => void;
  onDelete: (id: string) => void;
};

export function ConfigList({ configs, onLoad, onDelete }: ConfigListProps) {
  const [configToDelete, setConfigToDelete] = useState<SavedConfig | null>(null);

  const confirmDelete = () => {
    if (configToDelete) onDelete(configToDelete.id);
    setConfigToDelete(null);
  };

  return (
    <div className="space-y-2">
      {configs.map((c) => (
        <ConfigRow
          key={c.id}
          config={c}
          onLoad={() => onLoad(c.id)}
          onDelete={() => setConfigToDelete(c)}
        />
      ))}

      <Dialog open={configToDelete !== null} onOpenChange={() => setConfigToDelete(null)}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>{STRINGS.garage.deleteTitle}</DialogTitle>
            <DialogDescription>
              {t(STRINGS.garage.deleteBlurb, { name: configToDelete?.name ?? "" })}
            </DialogDescription>
          </DialogHeader>

          <DialogFooter>
            <Button variant="secondary" onClick={() => setConfigToDelete(null)}>
              {STRINGS.common.cancel}
            </Button>
            <Button onClick={confirmDelete}>{STRINGS.garage.delete}</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
