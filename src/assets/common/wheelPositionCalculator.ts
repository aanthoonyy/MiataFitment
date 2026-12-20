import { Settings } from "@/types/settings";
import {
    cornerAnchor,
    isFront,
    isLeft as isLeftCorner,
    type CarModel,
    type WheelPosition,
} from "@/constants/wheelPositions";
import { axleSettings } from "./axleSettings";
import { clampCamber, casterShiftForwardFt } from "@/utils/suspensionGeometry";
import { wheelRotation } from "@/utils/wheelRotation";
import { mmToFeet } from "@/utils/unitConversions";
import type { WheelPositionData } from "@/types/fitment";


export function calculateWheelPosition(
    position: WheelPosition,
    settings: Settings,
    model: CarModel = "na", // Default to NA for backward compatibility
): WheelPositionData {
    const isLeft = isLeftCorner(position);

    const {
        camberDeg,
        toeRad,
        rideHeightFt,
        wheelOffsetMm,
        wheelSpacerMm,
    } = axleSettings(position, settings);

    const anchor = cornerAnchor(model, position);
    const casterShiftFt = isFront(position) ? casterShiftForwardFt(settings.frontCasterDeg) : 0;

    const { xRad, zRad } = wheelRotation(position, clampCamber(camberDeg), toeRad);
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
            z: anchor.z + offset + spacer,
        },
    };
}
