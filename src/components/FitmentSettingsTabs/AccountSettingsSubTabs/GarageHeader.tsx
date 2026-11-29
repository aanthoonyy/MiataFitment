import { STRINGS, t } from "@/i18n/strings";

type GarageHeaderProps = {
  maxSaves: number;
  count: number;
};

export function GarageHeader({ maxSaves, count }: GarageHeaderProps) {
  return (
    <div className="flex items-start justify-between gap-3">
      <div className="min-w-0">
        <div className="flex items-center gap-2 text-sm font-bold text-ink">
          <span className="h-2.5 w-2.5 rounded-full bg-gradient-to-b from-[#9be86f] to-leaf shadow-[inset_0_1px_0_rgba(255,255,255,0.8)]" />
          {STRINGS.garage.title}
        </div>
        <p className="mt-1 text-sm text-muted-foreground">
          {t(STRINGS.garage.blurb, { maxSaves })}
        </p>
      </div>

      <div className="shrink-0 text-xs text-muted-foreground">
        {t(STRINGS.garage.usage, { count, maxSaves })}
      </div>
    </div>
  );
}
