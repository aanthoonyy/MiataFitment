import { useEffect, useRef } from "react";

// Movement before a press counts as a drag rather than a click on a tab.
const DRAG_THRESHOLD_PX = 5;

/**
 * Lets a mouse drag a horizontally scrolling row the way a finger swipes it.
 * Touch keeps the browser's own scrolling; a click that turned into a drag is
 * swallowed so it doesn't also select whatever it was released over.
 *
 * Also marks which ends have more content past them (`data-fade` of "left",
 * "right" or "both") so the stylesheet can fade only those edges.
 */
export function useDragScroll<T extends HTMLElement>() {
  const ref = useRef<T>(null);

  useEffect(() => {
    const row = ref.current;
    if (!row) return;

    let startX = 0;
    let startScroll = 0;
    let pressed = false;
    let dragged = false;

    const onDown = (e: PointerEvent) => {
      if (e.pointerType !== "mouse" || e.button !== 0) return;
      pressed = true;
      dragged = false;
      startX = e.clientX;
      startScroll = row.scrollLeft;
    };
    const onMove = (e: PointerEvent) => {
      if (!pressed) return;
      const distance = e.clientX - startX;
      if (!dragged && Math.abs(distance) < DRAG_THRESHOLD_PX) return;
      dragged = true;
      row.scrollLeft = startScroll - distance;
    };
    const onUp = () => {
      pressed = false;
    };
    const onClick = (e: MouseEvent) => {
      if (!dragged) return;
      e.preventDefault();
      e.stopPropagation();
      dragged = false;
    };

    const markFades = () => row.setAttribute("data-fade", hiddenEnds(row));
    const resizeObserver = new ResizeObserver(markFades);
    resizeObserver.observe(row);
    markFades();

    row.addEventListener("scroll", markFades, { passive: true });
    row.addEventListener("pointerdown", onDown);
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    row.addEventListener("click", onClick, true);
    return () => {
      resizeObserver.disconnect();
      row.removeEventListener("scroll", markFades);
      row.removeEventListener("pointerdown", onDown);
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      row.removeEventListener("click", onClick, true);
    };
  }, []);

  return ref;
}

// Slack for sub-pixel scroll positions, so a row scrolled fully over reads as at the end.
const EDGE_SLACK_PX = 1;

function hiddenEnds(row: HTMLElement) {
  const moreLeft = row.scrollLeft > EDGE_SLACK_PX;
  const moreRight = row.scrollLeft + row.clientWidth < row.scrollWidth - EDGE_SLACK_PX;
  if (moreLeft && moreRight) return "both";
  if (moreLeft) return "left";
  if (moreRight) return "right";
  return "none";
}
