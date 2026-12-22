import { Button } from "@/components/ui/button";
import type { SavedConfig } from "@/types/garage";
import { payloadToPreview } from "@/utils/garagePayload";
import { STRINGS } from "@/i18n/strings";

interface ConfigRowProps {
  config: SavedConfig;
  onLoad: () => void;
  onDelete: () => void;
}

export function ConfigRow({ config, onLoad, onDelete }: ConfigRowProps) {
  const derivedPreview = payloadToPreview(config.payload);

  return (
    <div className="flex flex-col rounded-xl border border-zinc-200 bg-white">
      <div className="p-3">
        <div className="flex items-center gap-2">
          <div className="truncate text-sm font-medium">{config.name}</div>
        </div>

        {derivedPreview ? (
          <div className="mt-1 line-clamp-2 text-xs text-muted-foreground">{derivedPreview}</div>
        ) : null}
      </div>

      <div className="flex w-full gap-2 border-t border-zinc-200 p-2">
        <Button variant="secondary" onClick={onLoad} className="flex-1">
          {STRINGS.garage.load}
        </Button>

        <Button variant="destructive" onClick={onDelete} className="flex-1">
          {STRINGS.garage.delete}
        </Button>
      </div>
    </div>
  );
}
