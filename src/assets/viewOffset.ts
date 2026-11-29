import * as THREE from "three";

// Matches Tailwind's `sm` breakpoint, below which the settings panel is a bottom sheet.
const SHEET_MAX_WIDTH_PX = 640;
// Height the floating header takes at the top of the screen.
const HEADER_CLEARANCE_PX = 72;

/**
 * On phones, shifts the rendered image so the car is centred in the sky left
 * between the header and the settings sheet. Desktop is left alone: the side
 * panel covers little enough that sliding the car sideways is more distracting
 * than helpful. Only the projection moves — the camera and
 * orbit controls are untouched, so the user's view survives the panel toggling.
 *
 * Reads the panel's live rect, so during its slide transition the car glides with it.
 */
export function centreInUncoveredArea(camera: THREE.PerspectiveCamera, panel: Element | null) {
    const width = window.innerWidth;
    const height = window.innerHeight;
    // Desktop never shifts, so don't force a layout read every frame there.
    const { x, y } = panel && width < SHEET_MAX_WIDTH_PX
        ? coveredShift(panel.getBoundingClientRect(), height)
        : { x: 0, y: 0 };

    if (camera.view?.offsetX === x && camera.view?.offsetY === y) return;
    camera.setViewOffset(width, height, x, y, width, height);
}

/** Distance from the screen's centre to the centre of the sky between header and sheet. */
function coveredShift(rect: DOMRect, height: number) {
    const sheetTop = Math.min(Math.max(rect.top, 0), height);
    const skyCentre = (HEADER_CLEARANCE_PX + sheetTop) / 2;
    return { x: 0, y: Math.max(0, Math.round(height / 2 - skyCentre)) };
}
