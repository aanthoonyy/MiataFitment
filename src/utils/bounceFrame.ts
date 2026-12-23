import { axleSettings } from "@/utils/axleSettings";
import { camberFromHubToFender, hubToFenderAtRest } from "./suspensionGeometry";
import { wheelRotation } from "./wheelRotation";
import { axleOf } from "@/constants/wheelPositions";
import type { Settings } from "@/types/settings";
import type { CarModel, WheelPosition, WheelRotation } from "@/types/car";

// Compressing the suspension closes up hub-to-fender, and hub-to-fender drives
// camberDeg, so a corner gains camberDeg as the body drops. Only the change is
// applied on top of the user's setting: the static part is already in it.
//
// Deliberately not routed through calculateWheelPosition, which clamps camberDeg
// to the slider's range. Mid-bounce camberDeg can legitimately leave that range.
//
// The hub stays where it rests. Bouncing swings both arms and leaves the eccentric bolts alone,
// so the sideways shift from adjusting camber doesn't change.
export function bounceCornerRotation(
  corner: WheelPosition,
  settings: Settings,
  model: CarModel,
  bodyDropIn: number,
): WheelRotation {
  const axle = axleOf(corner);

  const { camberDeg, toeRad, rideHeightFt } = axleSettings(corner, settings);

  const hubToFenderRestIn = hubToFenderAtRest(model, axle, rideHeightFt);
  const camberDeltaDeg =
    camberFromHubToFender(axle, hubToFenderRestIn - bodyDropIn) - camberFromHubToFender(axle, hubToFenderRestIn);

  return wheelRotation(corner, camberDeg + camberDeltaDeg, toeRad);
}
