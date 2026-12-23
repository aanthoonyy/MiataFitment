// How the drawn textures are divided up, shared by the code that paints them and the code that
// lays them on the rubber.

/** Width over height of the lettering's texture. */
export const LETTERING_ASPECT = 8;

/**
 * Where the relief texture changes from sidewall to shoulder and from shoulder to crown, as a
 * fraction of the way from the bead to the middle of the tread.
 */
export const RELIEF_SHOULDER_START = 0.42;
export const RELIEF_CROWN_START = 0.54;
