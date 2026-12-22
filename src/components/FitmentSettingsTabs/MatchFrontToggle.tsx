import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { STRINGS } from "@/i18n/strings";

interface MatchFrontToggleProps {
  id: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export function MatchFrontToggle({ id, checked, onChange }: MatchFrontToggleProps) {
  return (
    <div className="flex items-center gap-2">
      <Checkbox id={id} checked={checked} onCheckedChange={(value) => onChange(value === true)} />
      <Label htmlFor={id} className="text-xs text-muted-foreground">
        {STRINGS.wheels.matchFront}
      </Label>
    </div>
  );
}
