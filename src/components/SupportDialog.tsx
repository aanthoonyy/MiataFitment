import { useEffect } from "react";
import * as DialogPrimitive from "@radix-ui/react-dialog";
import { Bug, ShoppingBag, Star, X } from "lucide-react";

import { LINKS } from "@/constants/links";
import { STRINGS } from "@/i18n/strings";
import { useUIStore } from "@/stores";
import type { SecondaryLinkProps } from "@/types/props/app";

// Flip back on when stickers are in stock again.
const STICKERS_AVAILABLE = false;

// Set once the popup has been shown, so it only greets a browser's first visit.
const SEEN_KEY = "mf-support-seen";

function hasSeenSupport(): boolean {
  try {
    return localStorage.getItem(SEEN_KEY) === "1";
  } catch {
    return false;
  }
}

function markSupportSeen() {
  try {
    localStorage.setItem(SEEN_KEY, "1");
  } catch {
    // Storage blocked; the popup will just show again next visit.
  }
}

export function SupportDialog() {
  const isOpen = useUIStore((s) => s.isSupportOpen);
  const setOpen = useUIStore((s) => s.setSupportOpen);

  useEffect(() => {
    // With nothing to buy, it waits behind the heart button instead of greeting anyone.
    if (!STICKERS_AVAILABLE || hasSeenSupport()) return;
    markSupportSeen();
    setOpen(true);
  }, [setOpen]);

  return (
    <DialogPrimitive.Root open={isOpen} onOpenChange={setOpen}>
      <DialogPrimitive.Portal>
        <DialogPrimitive.Overlay className="fixed inset-0 z-[80] bg-[#0f3a5a]/25 backdrop-blur-[3px]" />
        <DialogPrimitive.Content className="aero-glass fixed left-1/2 top-1/2 z-[90] w-[calc(100vw-2rem)] max-w-md -translate-x-1/2 -translate-y-1/2 overflow-hidden rounded-[28px] outline-none">
          <div className="aero-sky relative h-44">
            <div className="aero-bubble right-6 top-4 h-12 w-12" />
            <div className="aero-bubble left-5 top-10 h-6 w-6 [animation-delay:-4s]" />
            <img
              src="/stickerexample.png"
              alt={STRINGS.support.stickerAlt}
              className="absolute bottom-0 left-1/2 h-40 -translate-x-1/2 rotate-[-4deg] rounded-2xl border-4 border-white object-cover shadow-xl"
            />
          </div>

          <div className="p-6 text-center">
            <p className="text-[11px] font-bold uppercase tracking-widest text-leaf">{STRINGS.support.kicker}</p>
            <DialogPrimitive.Title className="mt-1 text-xl font-extrabold tracking-tight text-ink">
              {STRINGS.support.title}
            </DialogPrimitive.Title>
            <DialogPrimitive.Description className="mt-2 text-sm text-muted-foreground">
              {STRINGS.support.blurb}
            </DialogPrimitive.Description>

            {STICKERS_AVAILABLE ? (
              <a
                href={LINKS.sticker}
                target="_blank"
                rel="noopener noreferrer"
                className="aero-gloss aero-gloss-leaf mt-5 flex h-12 items-center justify-center gap-2 rounded-full text-base font-bold"
              >
                <ShoppingBag className="h-5 w-5" />
                {STRINGS.support.buySticker}
              </a>
            ) : (
              <div
                aria-disabled="true"
                className="mt-5 flex h-12 cursor-not-allowed items-center justify-center gap-2 rounded-full border border-white bg-gradient-to-b from-white/80 to-[#e3f3fd]/80 text-base font-bold text-muted-foreground"
              >
                <ShoppingBag className="h-5 w-5" />
                {STRINGS.support.stickersSoldOut}
              </div>
            )}

            <div className="mt-2 grid grid-cols-2 gap-2">
              <SecondaryLink
                href={LINKS.repo}
                icon={<Star className="h-4 w-4 fill-amber-300 text-amber-500" />}
                label={STRINGS.support.starRepo}
              />
              <SecondaryLink
                href={LINKS.issues}
                icon={<Bug className="h-4 w-4 text-brand" />}
                label={STRINGS.support.openIssue}
              />
            </div>

            <DialogPrimitive.Close className="mt-4 text-sm font-semibold text-brand-darker hover:underline">
              {STRINGS.support.dismiss} →
            </DialogPrimitive.Close>
          </div>

          <DialogPrimitive.Close
            className="absolute right-3 top-3 flex h-8 w-8 items-center justify-center rounded-full bg-white/80 text-ink shadow hover:bg-white"
            aria-label={STRINGS.common.close}
          >
            <X className="h-4 w-4" />
          </DialogPrimitive.Close>
        </DialogPrimitive.Content>
      </DialogPrimitive.Portal>
    </DialogPrimitive.Root>
  );
}

function SecondaryLink({ href, icon, label }: SecondaryLinkProps) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="flex h-11 items-center justify-center gap-2 rounded-full border border-white bg-gradient-to-b from-white to-[#e3f3fd] text-sm font-semibold text-ink shadow-[0_2px_6px_-2px_rgba(19,64,95,0.3)] transition hover:brightness-105"
    >
      {icon}
      {label}
    </a>
  );
}
