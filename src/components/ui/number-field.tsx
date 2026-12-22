import * as React from "react";
import { Minus, Plus } from "lucide-react";

import { Input } from "@/components/ui/input";
import { clampToRange, type SettingRange } from "@/constants/settingRanges";
import { STRINGS, t } from "@/i18n/strings";
import { cn } from "@/lib/utils";
import { acceptTypedNumber, readNumberEntry, settleNumberEntry } from "@/utils/numberEntry";

// Long enough to type the second digit of "45", short enough to still feel live.
const UNFINISHED_ENTRY_DELAY_MS = 400;

const STEP_BUTTON =
  "flex h-9 w-8 shrink-0 items-center justify-center rounded-md border border-input text-ink/70 transition-colors hover:bg-white hover:text-ink disabled:pointer-events-none disabled:opacity-40 pointer-coarse:w-11 [&_svg]:h-3.5 [&_svg]:w-3.5";

interface NumberFieldProps {
  id: string;
  label: string;
  value: number;
  range: SettingRange;
  onChange: (value: number) => void;
  disabled?: boolean;
  className?: string;
}

/**
 * A numeric input that keeps the car live while you type, without showing it
 * the numbers you pass through on the way.
 *
 * The box holds exactly what was typed. Going from 9 to 10 passes through ""
 * and "1", neither of which is a wheel width, so nothing is committed until
 * "10". Where a half-typed number is itself a real size, it waits a moment.
 */
function NumberField({ id, label, value, range, onChange, disabled, className }: NumberFieldProps) {
  // null while nobody is typing, when the box simply shows the value.
  const [draft, setDraft] = React.useState<string | null>(null);
  const [wasClamped, setWasClamped] = React.useState(false);
  const valueAtFocus = React.useRef(value);
  const pendingCommit = React.useRef<{ timer: number; run: () => void } | null>(null);

  const cancelPending = () => {
    window.clearTimeout(pendingCommit.current?.timer);
    pendingCommit.current = null;
  };

  const commit = (next: number) => {
    cancelPending();
    if (next !== value) onChange(next);
  };

  const commitAfterPause = (next: number) => {
    cancelPending();
    const run = () => {
      pendingCommit.current = null;
      onChange(next);
    };
    pendingCommit.current = { timer: window.setTimeout(run, UNFINISHED_ENTRY_DELAY_MS), run };
  };

  // Switching tabs unmounts the field without a blur; keep what was typed.
  React.useEffect(
    () => () => {
      window.clearTimeout(pendingCommit.current?.timer);
      pendingCommit.current?.run();
    },
    [],
  );

  const handleTyping = (raw: string) => {
    const text = acceptTypedNumber(raw, range);
    if (text === null) return;
    setDraft(text);
    setWasClamped(false);

    const entry = readNumberEntry(text, range);
    if (entry.state === "finished") commit(entry.value);
    else if (entry.state === "maybeUnfinished") commitAfterPause(entry.value);
    else cancelPending();
  };

  const settle = () => {
    if (draft === null) return;
    const settled = settleNumberEntry(draft, range);
    setDraft(null);
    setWasClamped(settled !== null && settled !== Number.parseFloat(draft));
    if (settled === null) cancelPending();
    else commit(settled);
  };

  const step = (direction: 1 | -1) => {
    const from = settleNumberEntry(draft ?? "", range) ?? value;
    setDraft(null);
    setWasClamped(false);
    commit(clampToRange(from + direction * range.step, range));
  };

  const flipSign = () => {
    setDraft(null);
    setWasClamped(false);
    commit(clampToRange(-value, range));
  };

  const restore = () => {
    setDraft(null);
    setWasClamped(false);
    commit(valueAtFocus.current);
  };

  const handleKeyDown = (event: React.KeyboardEvent) => {
    if (event.key === "ArrowUp") step(1);
    else if (event.key === "ArrowDown") step(-1);
    else if (event.key === "Escape") restore();
    else {
      if (event.key === "Enter") settle();
      return;
    }
    event.preventDefault();
  };

  const hintId = `${id}-hint`;

  return (
    <div className={className}>
      <div className="flex items-center gap-1">
        <button
          type="button"
          tabIndex={-1}
          className={STEP_BUTTON}
          disabled={disabled || value <= range.min}
          aria-label={t(STRINGS.numberField.decrease, { label })}
          onClick={() => step(-1)}
        >
          <Minus />
        </button>

        <Input
          id={id}
          className="h-9 min-w-0 px-1 text-center tabular-nums"
          type="text"
          inputMode="decimal"
          autoComplete="off"
          role="spinbutton"
          aria-valuenow={value}
          aria-valuemin={range.min}
          aria-valuemax={range.max}
          aria-describedby={wasClamped ? hintId : undefined}
          value={draft ?? String(value)}
          disabled={disabled}
          onFocus={() => {
            valueAtFocus.current = value;
          }}
          onChange={(event) => handleTyping(event.target.value)}
          onKeyDown={handleKeyDown}
          onBlur={settle}
        />

        {/* Phone number pads have no minus key. */}
        {range.min < 0 ? (
          <button
            type="button"
            tabIndex={-1}
            className={cn(STEP_BUTTON, "hidden text-base font-semibold pointer-coarse:flex")}
            disabled={disabled}
            aria-label={t(STRINGS.numberField.flipSign, { label })}
            onClick={flipSign}
          >
            ±
          </button>
        ) : null}

        <button
          type="button"
          tabIndex={-1}
          className={STEP_BUTTON}
          disabled={disabled || value >= range.max}
          aria-label={t(STRINGS.numberField.increase, { label })}
          onClick={() => step(1)}
        >
          <Plus />
        </button>
      </div>

      {wasClamped ? (
        <p id={hintId} role="status" className="mt-1 text-[11px] text-brand-darker">
          {t(STRINGS.numberField.limits, { min: range.min, max: range.max })}
        </p>
      ) : null}
    </div>
  );
}

export { NumberField };
