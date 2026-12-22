import { resolveBodyParts } from "@/constants/bodyParts";
import { DEFAULT_CAR_COLOR, DEFAULT_CAR_METALLIC } from "@/constants/carColors";

import { DEFAULT_WHEEL_FINISH, WHEEL_PARTS, WHEEL_SURFACES } from "@/constants/wheelFinish";
import type { BodyParts } from "@/types/bodyParts";
import type { CarAppearance, CarPaint, WheelFinish, WheelPartFinish, WheelSurface } from "@/types/appearance";
import type { CarModel } from "@/types/car";

const HEX_COLOR = /^#[0-9a-f]{6}$/i;

function readWheelPartFinish(input: unknown, fallback: WheelPartFinish): WheelPartFinish {
  const raw = input && typeof input === "object" ? (input as Partial<WheelPartFinish>) : {};
  return {
    hex: typeof raw.hex === "string" && HEX_COLOR.test(raw.hex) ? raw.hex : fallback.hex,
    surface: WHEEL_SURFACES.includes(raw.surface as WheelSurface) ? (raw.surface as WheelSurface) : fallback.surface,
  };
}

// Configs saved before wheels could be coloured have no entry, and read as chrome.
function readWheelFinish(input: unknown): WheelFinish {
  const raw = input && typeof input === "object" ? (input as Record<string, unknown>) : {};
  return Object.fromEntries(
    WHEEL_PARTS.map((part) => [part, readWheelPartFinish(raw[part], DEFAULT_WHEEL_FINISH[part])]),
  ) as WheelFinish;
}

export function readCarAppearance(model: CarModel, input: unknown): CarAppearance {
  const raw = input && typeof input === "object" ? (input as Record<string, unknown>) : {};
  const parts = raw.parts && typeof raw.parts === "object" ? (raw.parts as Partial<BodyParts>) : {};
  const paint = raw.paint && typeof raw.paint === "object" ? (raw.paint as Partial<CarPaint>) : {};
  return {
    parts: resolveBodyParts(model, parts),
    paint: {
      hex: typeof paint.hex === "string" && HEX_COLOR.test(paint.hex) ? paint.hex : DEFAULT_CAR_COLOR,
      metallic: typeof paint.metallic === "boolean" ? paint.metallic : DEFAULT_CAR_METALLIC,
    },
    wheels: readWheelFinish(raw.wheels),
  };
}
