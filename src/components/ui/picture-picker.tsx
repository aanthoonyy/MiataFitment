import { STRINGS } from "@/i18n/strings";
import type { PicturePickerProps } from "@/types/props/ui";

const COLUMNS = { square: "grid-cols-4", wide: "grid-cols-2" };
const PICTURE_SHAPES = { square: "aspect-square", wide: "aspect-[3/2]" };
const CURRENT_PICTURE_SHAPES = { square: "h-10 w-10", wide: "h-10 w-[60px]" };

function Picture({ src, className }: { src: string | null; className: string }) {
  return src ? (
    <img src={src} alt="" loading="lazy" className={`${className} object-contain`} />
  ) : (
    // Something with no model has nothing to render, so it gets a plain disc.
    <div className={`${className} rounded-full border-4 border-muted-foreground/30`} />
  );
}

// The current choice, with a grid of every option to pick from behind it.
// Pictures rather than a list, since names like "E05" say nothing on their own.
export function PicturePicker<T extends string>({
  label,
  options,
  selected,
  shape,
  open,
  onOpenChange,
  onSelect,
}: PicturePickerProps<T>) {
  const current = options.find((option) => option.value === selected);

  return (
    <div className="space-y-2">
      <div className="text-xs font-medium leading-none text-muted-foreground">{label}</div>
      <button
        type="button"
        onClick={() => onOpenChange(!open)}
        aria-expanded={open}
        aria-label={`${label}: ${current?.label ?? ""}`}
        className="flex w-full items-center gap-3 rounded-md border px-2 py-1.5 text-left hover:bg-muted"
      >
        <Picture src={current?.picture ?? null} className={`${CURRENT_PICTURE_SHAPES[shape]} shrink-0`} />
        <span className="min-w-0 flex-1 truncate text-sm font-medium">{current?.label}</span>
        <span className="text-xs text-muted-foreground">{STRINGS.common.change}</span>
      </button>

      {open ? (
        <div className={`grid max-h-72 ${COLUMNS[shape]} gap-1.5 overflow-y-auto rounded-md border p-1.5`}>
          {options.map((option) => (
            <button
              key={option.value}
              type="button"
              title={option.label}
              aria-pressed={option.value === selected}
              onClick={() => {
                onSelect(option.value);
                onOpenChange(false);
              }}
              className={[
                "relative flex flex-col items-center gap-0.5 rounded-md p-1 transition",
                option.value === selected ? "bg-muted ring-2 ring-foreground" : "hover:bg-muted",
              ].join(" ")}
            >
              <Picture src={option.picture} className={`${PICTURE_SHAPES[shape]} w-full`} />
              <span className="w-full truncate text-center text-[10px]">{option.label}</span>
              {option.badge ? (
                <span className="absolute right-0.5 top-0.5 rounded bg-foreground/80 px-1 text-[8px] text-background">
                  {option.badge}
                </span>
              ) : null}
            </button>
          ))}
        </div>
      ) : null}
    </div>
  );
}
