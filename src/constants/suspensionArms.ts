import type { CarModel } from "@/types/car";

/** Only the NA has published measurements to work its upper arms out from. */
export const offersUpperArms = (model: CarModel): boolean => model === "na";
