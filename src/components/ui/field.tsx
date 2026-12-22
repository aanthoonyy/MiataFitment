import { Label } from "@/components/ui/label";
import { cn } from "@/lib/utils";
import type { FieldProps } from "@/types/props/ui";

function Field({ id, label, unit, valueText, className, children }: FieldProps) {
  return (
    <div className={cn("space-y-1.5", className)}>
      <div className="flex items-baseline justify-between gap-2">
        <Label htmlFor={id} className="text-xs text-muted-foreground">
          {label}
        </Label>

        <div className="flex items-baseline gap-2">
          {unit ? <span className="text-[11px] text-muted-foreground">{unit}</span> : null}
          {valueText ? <span className="text-xs text-foreground tabular-nums">{valueText}</span> : null}
        </div>
      </div>

      {children}
    </div>
  );
}

export { Field };
