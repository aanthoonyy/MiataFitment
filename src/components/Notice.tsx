import { useEffect } from "react";
import { X } from "lucide-react";

import { STRINGS } from "@/i18n/strings";
import { useUIStore } from "@/stores";

// Long enough to read it, look at the car, and decide to go back.
const NOTICE_DURATION_MS = 10000;

/** One passing message, with a way back if it was about replacing the build. */
export function Notice() {
  const notice = useUIStore((state) => state.notice);
  const setNotice = useUIStore((state) => state.setNotice);

  useEffect(() => {
    if (!notice) return;
    const timer = window.setTimeout(() => setNotice(null), NOTICE_DURATION_MS);
    return () => window.clearTimeout(timer);
  }, [notice, setNotice]);

  return (
    <div
      role="status"
      aria-live="polite"
      className="pointer-events-none fixed inset-x-3 top-20 z-[70] flex justify-center"
    >
      {notice ? (
        <div className="aero-glass pointer-events-auto flex items-center gap-3 rounded-full py-2 pl-4 pr-2 text-sm font-semibold text-ink">
          <span>{notice.message}</span>
          {notice.undo ? (
            <button
              type="button"
              className="aero-gloss h-8 rounded-full px-3 text-sm font-bold"
              onClick={() => {
                notice.undo?.();
                setNotice(null);
              }}
            >
              {STRINGS.notices.undo}
            </button>
          ) : null}
          <button
            type="button"
            className="flex h-8 w-8 items-center justify-center rounded-full hover:bg-white/80"
            aria-label={STRINGS.common.close}
            onClick={() => setNotice(null)}
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      ) : null}
    </div>
  );
}
