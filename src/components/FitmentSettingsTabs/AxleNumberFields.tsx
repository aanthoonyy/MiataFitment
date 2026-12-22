import { Field } from "@/components/ui/field";
import { NumberField } from "@/components/ui/number-field";

import { useSetting } from "@/hooks/useSetting";

import type { AxleNumberFieldProps, AxleNumberFieldsProps } from "@/types/props/settings";

function AxleNumberField({ axle, field, disabled }: AxleNumberFieldProps) {
  const inputId = `${axle}-${field.id}`;
  const [value, setValue] = useSetting(field.keys[axle]);

  return (
    <Field id={inputId} label={field.label} unit={field.unit}>
      <NumberField
        id={inputId}
        label={field.label}
        value={value}
        range={field.range}
        onChange={setValue}
        disabled={disabled}
      />
    </Field>
  );
}

export function AxleNumberFields({ axle, fields, disabled }: AxleNumberFieldsProps) {
  return (
    <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
      {fields.map((field) => (
        <AxleNumberField key={field.id} axle={axle} field={field} disabled={disabled} />
      ))}
    </div>
  );
}
