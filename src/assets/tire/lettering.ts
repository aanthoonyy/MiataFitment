import * as THREE from "three";
import { LETTERING_ASPECT } from "@/constants/tireSkin";
import { STRINGS } from "@/i18n/strings";

const HEIGHT_PX = 128;
const WIDTH_PX = HEIGHT_PX * LETTERING_ASPECT;
// Bare rubber left all round, so the smaller mipmaps don't bleed letters past the edge.
const MARGIN_PX = 24;
// Fonts every phone and computer has some version of; the width is fitted, so any of them will do.
const FONT = `italic 900 100px "Arial Black", "Helvetica Neue", Arial, sans-serif`;
const ANISOTROPY = 8;

/** Draws the word as large as the texture allows, centred by its real height. */
function drawLettering(context: CanvasRenderingContext2D, text: string): void {
  context.font = FONT;
  const { width, actualBoundingBoxAscent: ascent, actualBoundingBoxDescent: descent } = context.measureText(text);
  const scale = Math.min((WIDTH_PX - 2 * MARGIN_PX) / width, (HEIGHT_PX - 2 * MARGIN_PX) / (ascent + descent));
  context.translate(WIDTH_PX / 2, HEIGHT_PX / 2);
  context.scale(scale, scale);
  context.fillText(text, -width / 2, (ascent - descent) / 2);
}

/** The site's name on bare rubber, for one stretch of sidewall. */
export function letteringTexture(rubberColor: string, letteringColor: string): THREE.Texture {
  const canvas = document.createElement("canvas");
  canvas.width = WIDTH_PX;
  canvas.height = HEIGHT_PX;
  const context = canvas.getContext("2d");
  if (context) {
    context.fillStyle = rubberColor;
    context.fillRect(0, 0, WIDTH_PX, HEIGHT_PX);
    context.fillStyle = letteringColor;
    drawLettering(context, STRINGS.brand.tireLettering);
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = ANISOTROPY;
  return texture;
}
