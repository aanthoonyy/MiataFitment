import { useRef, type PointerEvent } from "react";

// Movement before a touch counts as a drag rather than a tap or a scroll.
const DRAG_THRESHOLD_PX = 6;

/**
 * Lets a finger scroll the panel by swiping over a slider without moving it.
 *
 * Radix sets the value the moment a finger lands. For touches this holds that
 * back until the finger has gone sideways, or lifted without moving, then
 * replays the press. A vertical swipe never gets that far: `touch-pan-y` on the
 * slider hands it to the browser, which cancels the pointer.
 */
export function useSwipeSafeSlide() {
  const undecidedTouch = useRef<{ x: number; y: number } | null>(null);

  const replayPress = (event: PointerEvent) => {
    undecidedTouch.current = null;
    event.target.dispatchEvent(
      new window.PointerEvent("pointerdown", {
        pointerId: event.pointerId,
        pointerType: "mouse",
        clientX: event.clientX,
        clientY: event.clientY,
        bubbles: true,
        cancelable: true,
      }),
    );
  };

  return {
    onPointerDown: (event: PointerEvent) => {
      if (event.pointerType !== "touch") return;
      undecidedTouch.current = { x: event.clientX, y: event.clientY };
      event.preventDefault();
    },
    onPointerMove: (event: PointerEvent) => {
      const start = undecidedTouch.current;
      if (!start) return;
      const acrossPx = Math.abs(event.clientX - start.x);
      const downPx = Math.abs(event.clientY - start.y);
      if (acrossPx > DRAG_THRESHOLD_PX && acrossPx > downPx) replayPress(event);
      else event.preventDefault();
    },
    onPointerUp: (event: PointerEvent) => {
      const start = undecidedTouch.current;
      if (!start) return;
      const travelPx = Math.hypot(event.clientX - start.x, event.clientY - start.y);
      if (travelPx <= DRAG_THRESHOLD_PX) replayPress(event);
      undecidedTouch.current = null;
    },
    onPointerCancel: () => {
      undecidedTouch.current = null;
    },
  };
}
