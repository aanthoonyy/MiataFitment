import type { Axle, CarModel } from "@/constants/wheelPositions";
import { RIM_FLANGE_WIDTH_IN } from "@/constants/rimFlange";
import { inchesToMm, mmToFeet, inchesToFeet } from "@/utils/unitConversions";

/** A wheel owners report sitting level with the stock fenders. */
interface FlushWheel {
  widthIn: number;
  offsetMm: number;
}

interface ChassisSpecs {
  wheelbaseMm: number;
  trackMm: Record<Axle, number>;
  /** Offset of the wheel the track was quoted with; track alone doesn't locate the hub. */
  trackWheelOffsetMm: number;
  flushWheel: FlushWheel;
}

// Measured off the .glb in its own inches: distance along z towards the nose, height along y.
interface ShellMeasurements {
  archCentreIn: Record<Axle, number>;
  archLipHeightIn: Record<Axle, number>;
  archLipFromCentreIn: Record<Axle, number>;
  /** How much wider the front lips sit than they should once the rear ones are right. */
  frontLipExcessMm: number;
  /** Real inches the rear arch is modelled too low by, relative to the front one. */
  rearLipShortfallIn: number;
}

// The flush wheels size the bodies across the car. Factory overall width can't: the shells'
// arch lips sit further in from their widest point than the real ones, so matching it made
// every wheel poke too far. They are forum consensus, good to about 5 mm of offset.
//
// NA: 1990 brochure, 55.5/56.2 in. NB: 1999 on 14in +45 wheels, 55.3/56.3 in; the 2001
// figures on +40 wheels are 10 mm wider and give the same hub. ND: 1495/1505 mm.
//
// The NB's rear track is 8 mm over the brochure's, because its rear uprights are known to
// carry the hub 5 mm further out per side than the NA's. Its flush wheel is set so the same
// rear wheel pokes 5 mm less than on an NA, an owner's estimate nobody has measured.
const NA_SPECS: ChassisSpecs = {
  wheelbaseMm: 2265,
  trackMm: { front: 1410, rear: 1428 },
  trackWheelOffsetMm: 45,
  flushWheel: { widthIn: 8, offsetMm: 20 },
};
const NB_SPECS: ChassisSpecs = {
  wheelbaseMm: 2265,
  trackMm: { front: 1405, rear: 1438 },
  trackWheelOffsetMm: 45,
  flushWheel: { widthIn: 8, offsetMm: 16 },
};
const ND_SPECS: ChassisSpecs = {
  wheelbaseMm: 2310,
  trackMm: { front: 1495, rear: 1505 },
  trackWheelOffsetMm: 45,
  flushWheel: { widthIn: 8, offsetMm: 35 },
};

const NA_SHELL: ShellMeasurements = {
  archCentreIn: { front: 119.14, rear: 26.26 },
  archLipHeightIn: { front: -2.16, rear: -1.46 },
  archLipFromCentreIn: { front: 33.72, rear: 33.59 },
  // A 1991 on 15x9 +0 at -3.1 degrees, photographed head on, pokes about this much more.
  frontLipExcessMm: 8,
  rearLipShortfallIn: 0,
};
const NB_SHELL: ShellMeasurements = {
  archCentreIn: { front: 118.97, rear: 26.21 },
  archLipHeightIn: { front: -2.04, rear: -2.12 },
  archLipFromCentreIn: { front: 33.81, rear: 34.03 },
  // Cancels what widening the body for the rear would do to the front.
  frontLipExcessMm: 6,
  // The suspension matches the NA's and a stock car measured 13 in front, 13.75 in rear.
  rearLipShortfallIn: 0.75,
};
const ND_SHELL: ShellMeasurements = {
  archCentreIn: { front: 118.82, rear: 26.56 },
  archLipHeightIn: { front: -1.86, rear: -2.2 },
  archLipFromCentreIn: { front: 34.53, rear: 34.59 },
  frontLipExcessMm: 0,
  rearLipShortfallIn: 0,
};

// The NC has no shell or measurements of its own yet, so it borrows the NA's.
const CHASSIS_SPECS: Record<CarModel, ChassisSpecs> = { na: NA_SPECS, nb: NB_SPECS, nc: NA_SPECS, nd: ND_SPECS };
const SHELLS: Record<CarModel, ShellMeasurements> = { na: NA_SHELL, nb: NB_SHELL, nc: NA_SHELL, nd: ND_SHELL };

// Fore-aft middle of the wheelbase in the scene, where the camera expects the car.
const WHEELBASE_CENTRE_FT = -1;

// No factory figure is published per car: owners report 12.5-13.5 in on stock NA/NBs.
// The rear follows from the shell's own lip heights, since both hubs sit level.
const STOCK_FRONT_HUB_TO_FENDER_IN = 13;

/** Fore-aft position of an axle at stock caster. */
export function axlePositionFt(model: CarModel, axle: Axle): number {
  const halfWheelbaseFt = mmToFeet(CHASSIS_SPECS[model].wheelbaseMm / 2);
  return WHEELBASE_CENTRE_FT + (axle === "front" ? -halfWheelbaseFt : halfWheelbaseFt);
}

/** Distance from the car's centreline to the hub's wheel mounting face. */
function hubFaceFromCentreFt(model: CarModel, axle: Axle): number {
  const { trackMm, trackWheelOffsetMm } = CHASSIS_SPECS[model];
  return mmToFeet(trackMm[axle] / 2 + trackWheelOffsetMm);
}

/**
 * Where the scene puts the hub face. A shell can't be narrowed at one end only, so the
 * front wheels move out by what its lips are too wide, keeping poke true to the real car.
 */
export function drawnHubFaceFt(model: CarModel, axle: Axle): number {
  const lipExcessMm = axle === "front" ? SHELLS[model].frontLipExcessMm : 0;
  return hubFaceFromCentreFt(model, axle) + mmToFeet(lipExcessMm);
}

/** Vertical gap, in inches, between hub centre and fender lip on a stock car. */
export function stockHubToFender(model: CarModel, axle: Axle): number {
  if (axle === "front") return STOCK_FRONT_HUB_TO_FENDER_IN;
  const { archLipHeightIn, rearLipShortfallIn } = SHELLS[model];
  const modelledRiseIn = (archLipHeightIn.rear - archLipHeightIn.front) * lengthScale(model);
  return STOCK_FRONT_HUB_TO_FENDER_IN + modelledRiseIn + rearLipShortfallIn;
}

export interface ShellFit {
  /** Scene feet per shell inch: across the car, then for both its height and length. */
  widthScale: number;
  lengthScale: number;
  xFt: number;
  yFt: number;
  /** Nose-down tilt that lifts the rear arch to its real height. */
  noseDownRad: number;
}

/** Sizes a shell to the real car and sets its arches over the hubs at stock ride height. */
export function shellFit(model: CarModel, stockHubHeightFt: number): ShellFit {
  const { archCentreIn, archLipHeightIn, rearLipShortfallIn } = SHELLS[model];
  const lengthScaleFt = inchesToFeet(lengthScale(model));
  const noseDownRad = Math.asin(inchesToMm(rearLipShortfallIn) / CHASSIS_SPECS[model].wheelbaseMm);
  // The front arch stays put over its hub while the rest of the shell tilts around it.
  const archForwardFt = archCentreIn.front * lengthScaleFt;
  const archUpFt = archLipHeightIn.front * lengthScaleFt;
  const frontLipHeightFt = stockHubHeightFt + inchesToFeet(STOCK_FRONT_HUB_TO_FENDER_IN);
  return {
    widthScale: widthScale(model),
    lengthScale: lengthScaleFt,
    xFt: axlePositionFt(model, "front") + archForwardFt * Math.cos(noseDownRad) + archUpFt * Math.sin(noseDownRad),
    yFt: frontLipHeightFt - archUpFt * Math.cos(noseDownRad) + archForwardFt * Math.sin(noseDownRad),
    noseDownRad,
  };
}

// Averaged over the axles, because stretching the body can't move one arch without the other.
function widthScale(model: CarModel): number {
  const { widthIn, offsetMm } = CHASSIS_SPECS[model].flushWheel;
  const rimEdgeFromHubFt = inchesToFeet(widthIn / 2 + RIM_FLANGE_WIDTH_IN) - mmToFeet(offsetMm);
  const { front, rear } = SHELLS[model].archLipFromCentreIn;
  const hubFacesFt = hubFaceFromCentreFt(model, "front") + hubFaceFromCentreFt(model, "rear");
  return (hubFacesFt + 2 * rimEdgeFromHubFt) / (front + rear);
}

// The shells are modelled larger than life; this is how much they shrink by.
function lengthScale(model: CarModel): number {
  const { archCentreIn } = SHELLS[model];
  return CHASSIS_SPECS[model].wheelbaseMm / inchesToMm(archCentreIn.front - archCentreIn.rear);
}
