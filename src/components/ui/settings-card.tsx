import type * as React from "react";

import { Separator } from "@/components/ui/separator";
import { cn } from "@/lib/utils";

interface SettingsCardProps {
  title: string;
  /** Rendered opposite the title, for a toggle that governs the whole card. */
  action?: React.ReactNode;
  /** Greys the card out when its values are being driven from somewhere else. */
  dimmed?: boolean;
  className?: string;
  children: React.ReactNode;
}

function SettingsCard({ title, action, dimmed, className, children }: SettingsCardProps) {
  return (
    <div
      className={cn(
        "rounded-2xl border border-white/90 bg-white/70 p-4 shadow-[0_2px_8px_-2px_rgba(19,64,95,0.15)]",
        dimmed && "opacity-60",
        className,
      )}
    >
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-sm font-bold text-ink">
          <span className="h-2.5 w-2.5 rounded-full bg-gradient-to-b from-[#9be86f] to-leaf shadow-[inset_0_1px_0_rgba(255,255,255,0.8)]" />
          {title}
        </div>
        {action}
      </div>

      <Separator className="my-3" />

      {children}
    </div>
  );
}

export { SettingsCard };
