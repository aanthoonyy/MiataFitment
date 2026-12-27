import type { Settings } from "@/types/settings";
import { axleOf, cornerAnchor, isFront, isLeft as isLeftCorner } from "@/constants/wheelPositions";
import { offersUpperArms } from "@/constants/suspensionArms";
import { axleSettings } from "@/utils/axleSettings";
import { armShiftOutboardFt, clampCamber, casterShiftForwardFt } from "@/utils/suspensionGeometry";
import { wheelRotation } from "@/utils/wheelRotation";
import { mmToFeet } from "@/utils/unitConversions";
import type { WheelPositionData } from "@/types/fitment";
import type { CarModel, WheelPosition } from "@/types/car";

export function calculateWheelPosition(
  position: WheelPosition,
  settings: Settings,
  model: CarModel = "na", // Default to NA for backward compatibility
): WheelPositionData {
  const isLeft = isLeftCorner(position);

  const { camberDeg, upperCamberDeg, toeRad, rideHeightFt, wheelOffsetMm, wheelSpacerMm } = axleSettings(
    position,
    settings,
  );

  const anchor = cornerAnchor(model, position);
  const casterShiftFt = isFront(position) ? casterShiftForwardFt(settings.frontCasterDeg) : 0;

  const drawnCamberDeg = clampCamber(camberDeg);
  const axle = axleOf(position);
  const split = { camberDeg: drawnCamberDeg, upperCamberDeg: offersUpperArms(model) ? upperCamberDeg : 0 };
  const armShiftFt = armShiftOutboardFt({ model, axle, rideHeightFt }, split);

  const { xRad, zRad } = wheelRotation(position, drawnCamberDeg, toeRad);
  const offset = mmToFeet(isLeft ? -wheelOffsetMm : wheelOffsetMm);
  const spacer = mmToFeet(isLeft ? wheelSpacerMm : -wheelSpacerMm);

  return {
    rotation: {
      x: xRad,
      z: zRad,
    },
    position: {
      x: anchor.x - casterShiftFt,
      y: rideHeightFt,
      z: anchor.z + offset + spacer + (isLeft ? armShiftFt : -armShiftFt),
    },
  };
}
