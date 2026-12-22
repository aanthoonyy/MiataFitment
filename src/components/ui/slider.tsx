// components/ui/slider.tsx
import * as React from "react";
import * as SliderPrimitive from "@radix-ui/react-slider";

import { useSwipeSafeSlide } from "@/hooks/useSwipeSafeSlide";
import { cn } from "@/lib/utils";

const Slider = React.forwardRef<
  React.ElementRef<typeof SliderPrimitive.Root>,
  React.ComponentPropsWithoutRef<typeof SliderPrimitive.Root>
>(({ className, "aria-label": label, "aria-valuetext": valueText, ...props }, ref) => {
  const swipeSafeSlide = useSwipeSafeSlide();

  return (
    <SliderPrimitive.Root
      ref={ref}
      {...swipeSafeSlide}
      className={cn(
        "relative flex w-full touch-pan-y select-none items-center",
        className,
      )}
      {...props}
    >
      {/* Track */}
      <SliderPrimitive.Track className="relative h-2 w-full grow overflow-hidden rounded-full bg-sky/60 shadow-inner">
        {/* Filled range */}
        <SliderPrimitive.Range className="absolute h-full rounded-full bg-gradient-to-b from-[#7fd0ff] to-brand" />
      </SliderPrimitive.Track>

      {/* Thumb */}
      <SliderPrimitive.Thumb
        aria-label={label}
        aria-valuetext={valueText}
        className={cn(
          "block h-5 w-5 rounded-full border bg-gradient-to-b from-white to-[#dceffc] shadow-[0_2px_5px_rgba(19,64,95,0.35)]",
          "border-brand-dark",
          "transition-colors",
          "focus-visible:outline-none",
          "focus-visible:ring-2 focus-visible:ring-brand/60 focus-visible:ring-offset-2",
          "disabled:pointer-events-none disabled:opacity-50",
        )}
      />
    </SliderPrimitive.Root>
  );
});
Slider.displayName = SliderPrimitive.Root.displayName;

export { Slider };
