import { AUTH_INPUT, AUTH_LABEL } from "@/components/AuthLayout";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

interface AuthFieldProps extends Omit<React.ComponentProps<"input">, "onChange" | "ref"> {
  id: string;
  label: string;
  onChange: (value: string) => void;
}

export function AuthField({ id, label, onChange, ...input }: AuthFieldProps) {
  return (
    <div className="space-y-1.5">
      <Label htmlFor={id} className={AUTH_LABEL}>
        {label}
      </Label>
      <Input {...input} id={id} className={AUTH_INPUT} required onChange={(event) => onChange(event.target.value)} />
    </div>
  );
}
