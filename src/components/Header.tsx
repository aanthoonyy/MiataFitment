import { useState } from "react";
import { Check, Heart, SlidersHorizontal, Share2 } from "lucide-react";

import { useUIStore } from "@/stores";
import { useFitmentStore } from "@/stores/fitmentStore";
import { buildShareUrl } from "@/utils/shareableUrl";
import { STRINGS } from "@/i18n/strings";
import { cn } from "@/lib/utils";

// How long the share button stays showing "Copied!" before reverting.
const COPIED_FEEDBACK_MS = 2000;

const ICON_BUTTON =
  "flex h-9 items-center justify-center gap-1.5 rounded-full px-3 text-ink transition-colors hover:bg-white/80 [&_svg]:h-4 [&_svg]:w-4";

const Header = () => {
  const isSettingsOpen = useUIStore((s) => s.isSettingsOpen);
  const toggleSettings = useUIStore((s) => s.toggleSettings);
  const setSupportOpen = useUIStore((s) => s.setSupportOpen);
  const model = useFitmentStore((s) => s.model);
  const settings = useFitmentStore((s) => s.settings);
  const appearance = useFitmentStore((s) => s.appearance);
  const wheelDesign = useFitmentStore((s) => s.wheelDesign);
  const setNotice = useUIStore((s) => s.setNotice);
  const [copied, setCopied] = useState(false);

  const handleShare = async () => {
    const url = buildShareUrl({ model, settings, appearance, wheelDesign });
    try {
      await navigator.clipboard.writeText(url);
    } catch {
      setNotice({ message: STRINGS.notices.copyFailed });
      return;
    }
    setCopied(true);
    setTimeout(() => setCopied(false), COPIED_FEEDBACK_MS);
  };

  return (
    <div className="pointer-events-none fixed inset-x-0 top-0 z-50 flex items-start justify-between gap-2 p-3 sm:p-4">
      <div className="aero-glass pointer-events-auto flex items-center gap-2 rounded-full p-1.5 sm:pr-4">
        <img
          src="/faviconNoBG.webp"
          alt={STRINGS.brand.logoAlt}
          className="h-8 w-8 rounded-full bg-white/70 object-contain p-0.5"
        />
        <span className="hidden text-[15px] font-bold tracking-tight text-ink sm:block">{STRINGS.brand.name}</span>
      </div>

      <div className="aero-glass pointer-events-auto flex items-center gap-1 rounded-full p-1">
        <button
          type="button"
          className={cn(ICON_BUTTON, "text-rose-500")}
          onClick={() => setSupportOpen(true)}
          aria-label={STRINGS.support.open}
        >
          <Heart className="fill-rose-400" />
        </button>

        <button
          type="button"
          className={ICON_BUTTON}
          onClick={handleShare}
          aria-label={STRINGS.visualizer.copyShareLink}
        >
          {copied ? <Check /> : <Share2 />}
          {copied && <span className="text-sm font-semibold">{STRINGS.visualizer.copied}</span>}
        </button>

        <button
          type="button"
          className="aero-gloss flex h-9 items-center gap-1.5 rounded-full px-4 text-sm font-bold [&_svg]:h-4 [&_svg]:w-4"
          onClick={toggleSettings}
          aria-label={STRINGS.visualizer.openSettings}
          aria-pressed={isSettingsOpen}
        >
          <SlidersHorizontal />
          <span className="hidden sm:inline">{STRINGS.settings.title}</span>
        </button>
      </div>
    </div>
  );
};

export default Header;
