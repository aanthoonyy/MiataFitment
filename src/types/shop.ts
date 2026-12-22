export type ShopWheel = {
  width: number;
  offset: number;
  diameter: number;
};

export type ShopTire = {
  frontWidth: number;
  frontRatio: number;
  frontDiameter: number;
  rearWidth: number;
  rearRatio: number;
  rearDiameter: number;
  zipCode?: string;
  performance?: string;
};

export type BuyButtonProps =
  | { type: "wheel"; wheel: ShopWheel; label?: string }
  | { type: "tire"; tire: ShopTire; label?: string }
  | { type: "suspension"; label?: string };
