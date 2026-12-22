import { clampToRange, type SettingRange } from "@/constants/settingRanges";

// Anything that is a number or could become one with more typing.
const TYPEABLE_NUMBER = /^-?\d*\.?\d*$/;
const DIGITS = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9];

/** What typed text means for the car: a size, maybe a size, or nothing yet. */
export type NumberEntry =
  | { state: "finished" | "maybeUnfinished"; value: number }
  | { state: "unusable" };

/** Typed or pasted text tidied up, or null if it could never be a number in range. */
export function acceptTypedNumber(raw: string, range: SettingRange): string | null {
  const text = raw.trim().replace(",", ".").replace("\u2212", "-");
  if (!TYPEABLE_NUMBER.test(text)) return null;
  return text.startsWith("-") && range.min >= 0 ? null : text;
}

function parseTyped(text: string): number | null {
  const value = Number.parseFloat(text);
  return Number.isFinite(value) ? value : null;
}

const isInRange = (value: number, range: SettingRange) => value === clampToRange(value, range);

// "4" on its way to "45" is a real offset, but probably not the one being typed.
function couldTakeAnotherDigit(text: string, range: SettingRange): boolean {
  if (!/^-?[1-9]\d*$/.test(text)) return false;
  return DIGITS.some((digit) => isInRange(Number(`${text}${digit}`), range));
}

export function readNumberEntry(text: string, range: SettingRange): NumberEntry {
  const value = parseTyped(text);
  if (value === null || !isInRange(value, range)) return { state: "unusable" };
  return { state: couldTakeAnotherDigit(text, range) ? "maybeUnfinished" : "finished", value };
}

/** The value to settle on when typing stops, or null to keep the last good one. */
export function settleNumberEntry(text: string, range: SettingRange): number | null {
  const value = parseTyped(text);
  return value === null ? null : clampToRange(value, range);
}
