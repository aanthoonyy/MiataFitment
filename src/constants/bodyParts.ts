import { STRINGS } from "@/i18n/strings";
import type { Axle, CarModel } from "@/types/car";
import type { BodyPart, BodyParts, BodySlot } from "@/types/bodyParts";

export const BODY_SLOTS = [
  "bumperFront",
  "skirts",
  "fendersFront",
  "flaresFront",
  "flaresRear",
  "bumperRear",
  "roof",
  "wing",
  "headlights",
  "rack",
  "mirrors",
] as const;

export const STOCK_BODY_PART = "stock";
const SPLIT_SHELL: readonly CarModel[] = ["na", "nc"];
const ND_SHELL: readonly CarModel[] = ["nd"];
// The NB1 and NB2 differ only in their lamps and front bumper.
const NB_SHELL: readonly CarModel[] = ["nb", "nb2"];

const stockPart = (fits?: readonly CarModel[]): BodyPart => ({
  value: STOCK_BODY_PART,
  label: STRINGS.car.bodyPartNames.stock,
  model: null,
  fits,
});

const naStockPart = (slot: string): BodyPart => ({
  value: STOCK_BODY_PART,
  label: STRINGS.car.bodyPartNames.stock,
  model: `/body/na/${slot}/stock.glb`,
  fits: SPLIT_SHELL,
});

const NA_STOCK_FENDERS: BodyPart = {
  ...naStockPart("fenders-front"),
  cutArchModel: "/body/na/arches/front-cut.glb",
};

const nbStockPart = (slot: string, fits = NB_SHELL): BodyPart => ({
  value: STOCK_BODY_PART,
  label: STRINGS.car.bodyPartNames.stock,
  model: `/body/nb/${slot}/stock.glb`,
  fits,
});

const ndStockPart = (slot: string): BodyPart => ({
  value: STOCK_BODY_PART,
  label: STRINGS.car.bodyPartNames.stock,
  model: `/body/nd/${slot}/stock.glb`,
  fits: ND_SHELL,
});

const ndPart = (slot: string, value: string, label: string): BodyPart => ({
  value,
  label,
  model: `/body/nd/${slot}/${value}.glb`,
  fits: ND_SHELL,
});

const NB2_STOCK_FRONT: BodyPart = {
  value: STOCK_BODY_PART,
  label: STRINGS.car.bodyPartNames.stock,
  model: "/body/nb2/bumper-front/stock.glb",
  fits: ["nb2"],
};

const AFTERMARKET_MIRRORS = [
  { value: "vitaloni-california", label: STRINGS.car.bodyPartNames.VitaloniCalifornia },
  { value: "vitaloni-california-black", label: STRINGS.car.bodyPartNames.VitaloniCaliforniaBlack },
  { value: "vitaloni-california-chrome", label: STRINGS.car.bodyPartNames.VitaloniCaliforniaChrome },
  { value: "m2-1028", label: STRINGS.car.bodyPartNames.M21028Mirror },
  { value: "runabout-m2", label: STRINGS.car.bodyPartNames.RunaboutM2 },
  { value: "apr-gt3", label: STRINGS.car.bodyPartNames.APRGT3 },
  { value: "corns-v2", label: STRINGS.car.bodyPartNames.CornsV2 },
  { value: "jass-classic", label: STRINGS.car.bodyPartNames.JassClassic },
  { value: "vitaloni-baby-turbo", label: STRINGS.car.bodyPartNames.VitaloniBabyTurbo },
];

// The two doors are shaped differently, so each car has its own file with the feet seated on it.
const aftermarketMirrors = (model: "na" | "nb", fits: readonly CarModel[]): readonly BodyPart[] =>
  AFTERMARKET_MIRRORS.map(({ value, label }) => ({
    value,
    label,
    model: `/body/${model}/mirrors/${value}.glb`,
    fits,
  }));

const BODY_PARTS: Record<BodySlot, readonly BodyPart[]> = {
  bumperFront: [
    naStockPart("bumper-front"),
    nbStockPart("bumper-front", ["nb"]),
    NB2_STOCK_FRONT,
    ndStockPart("bumper-front"),
    { value: "ak", label: STRINGS.car.bodyPartNames.FrontBarAK, model: "/body/na/bumper-front/ak.glb", fits: ["na"] },
    { value: "bn", label: STRINGS.car.bodyPartNames.FrontBarBN, model: "/body/na/bumper-front/bn.glb", fits: ["na"] },
    { value: "hy", label: STRINGS.car.bodyPartNames.FrontBarHY, model: "/body/na/bumper-front/hy.glb", fits: ["na"] },
    {
      value: "lip-1",
      label: STRINGS.car.bodyPartNames.FrontBarLip1,
      model: "/body/na/bumper-front/lip-1.glb",
      fits: ["na"],
    },
    {
      value: "lip-2",
      label: STRINGS.car.bodyPartNames.FrontBarLip2,
      model: "/body/na/bumper-front/lip-2.glb",
      fits: ["na"],
    },
    {
      value: "lip-3",
      label: STRINGS.car.bodyPartNames.FrontBarLip3,
      model: "/body/na/bumper-front/lip-3.glb",
      fits: ["na"],
    },
    {
      value: "pitcrew",
      label: STRINGS.car.bodyPartNames.FrontBarPitcrew,
      model: "/body/na/bumper-front/pitcrew.glb",
      fits: ["na"],
    },
    {
      value: "wings-west",
      label: STRINGS.car.bodyPartNames.WingsWest,
      model: "/body/na/bumper-front/wings-west.glb",
      fits: ["na"],
    },
    {
      value: "garage-vary-1",
      label: STRINGS.car.bodyPartNames.GarageVary1,
      model: "/body/na/bumper-front/garage-vary-1.glb",
      fits: ["na"],
    },
    {
      value: "garage-vary-n",
      label: STRINGS.car.bodyPartNames.GarageVaryN,
      model: "/body/na/bumper-front/garage-vary-n.glb",
      fits: ["na"],
    },
    {
      value: "mazdaspeed-type-2",
      label: STRINGS.car.bodyPartNames.MazdaspeedType2,
      model: "/body/na/bumper-front/mazdaspeed-type-2.glb",
      fits: ["na"],
    },
    {
      value: "us-racing-sports",
      label: STRINGS.car.bodyPartNames.USRacingSports,
      model: "/body/na/bumper-front/us-racing-sports.glb",
      fits: ["na"],
    },
    {
      value: "bomex-big-mouth",
      label: STRINGS.car.bodyPartNames.BomexBigMouth,
      model: "/body/na/bumper-front/bomex-big-mouth.glb",
      fits: ["na"],
    },
    {
      value: "bomex-2light",
      label: STRINGS.car.bodyPartNames.Bomex2Light,
      model: "/body/na/bumper-front/bomex-2light.glb",
      fits: ["na"],
    },
    {
      value: "m2-1001",
      label: STRINGS.car.bodyPartNames.M21001,
      model: "/body/na/bumper-front/m2-1001.glb",
      fits: ["na"],
    },
    {
      value: "racing-beat",
      label: STRINGS.car.bodyPartNames.RacingBeat,
      model: "/body/na/bumper-front/racing-beat.glb",
      fits: ["na"],
    },
    {
      value: "veilside",
      label: STRINGS.car.bodyPartNames.VeilSideCombat,
      model: "/body/na/bumper-front/veilside.glb",
      fits: ["na"],
    },
    {
      value: "goda",
      label: STRINGS.car.bodyPartNames.Goda,
      model: "/body/na/bumper-front/goda.glb",
      fits: ["na"],
    },
    {
      value: "rs-aizawa",
      label: STRINGS.car.bodyPartNames.RSAizawa,
      model: "/body/na/bumper-front/rs-aizawa.glb",
      fits: ["na"],
    },
    {
      value: "nopro-ss",
      label: STRINGS.car.bodyPartNames.NoProSS,
      model: "/body/na/bumper-front/nopro-ss.glb",
      fits: ["na"],
    },
    {
      value: "nopro-gt",
      label: STRINGS.car.bodyPartNames.NoProGT,
      model: "/body/na/bumper-front/nopro-gt.glb",
      fits: ["na"],
    },
    {
      value: "le-mans",
      label: STRINGS.car.bodyPartNames.LeMans,
      model: "/body/na/bumper-front/le-mans.glb",
      fits: ["na"],
    },
    {
      value: "hundred-one",
      label: STRINGS.car.bodyPartNames.HundredOne,
      model: "/body/na/bumper-front/hundred-one.glb",
      fits: ["na"],
    },
    {
      value: "oem-lip-a",
      label: STRINGS.car.bodyPartNames.OEMLipA,
      model: "/body/na/bumper-front/oem-lip-a.glb",
      fits: ["na"],
    },
    {
      value: "oem-lip-b",
      label: STRINGS.car.bodyPartNames.RPackageLip,
      model: "/body/na/bumper-front/oem-lip-b.glb",
      fits: ["na"],
    },
    {
      value: "east-bear",
      label: STRINGS.car.bodyPartNames.EastBear,
      model: "/body/na/bumper-front/east-bear.glb",
      fits: ["na"],
    },
    {
      value: "rs-active-1",
      label: STRINGS.car.bodyPartNames.RSActive1,
      model: "/body/na/bumper-front/rs-active-1.glb",
      fits: ["na"],
    },
    {
      value: "rs-active-2",
      label: STRINGS.car.bodyPartNames.RSActive2,
      model: "/body/na/bumper-front/rs-active-2.glb",
      fits: ["na"],
    },
    {
      value: "rs-active-3",
      label: STRINGS.car.bodyPartNames.RSActive3,
      model: "/body/na/bumper-front/rs-active-3.glb",
      fits: ["na"],
    },
    {
      value: "dcuatro",
      label: STRINGS.car.bodyPartNames.DCuatro,
      model: "/body/na/bumper-front/dcuatro.glb",
      fits: ["na"],
    },
    {
      value: "tbo-lip",
      label: STRINGS.car.bodyPartNames.TBOLip,
      model: "/body/na/bumper-front/tbo-lip.glb",
      fits: ["na"],
    },
    {
      value: "nue-lip",
      label: STRINGS.car.bodyPartNames.NUELip,
      model: "/body/na/bumper-front/nue-lip.glb",
      fits: ["na"],
    },
    {
      value: "trap-lip",
      label: STRINGS.car.bodyPartNames.TRAPLip,
      model: "/body/na/bumper-front/trap-lip.glb",
      fits: ["na"],
    },
    {
      value: "charge-speed",
      label: STRINGS.car.bodyPartNames.ChargeSpeed,
      model: "/body/nb/bumper-front/charge-speed.glb",
      fits: ["nb"],
    },
    {
      value: "dcuatro-nb",
      label: STRINGS.car.bodyPartNames.DCuatro,
      model: "/body/nb/bumper-front/dcuatro-nb.glb",
      fits: ["nb"],
    },
    {
      value: "garage-vary-n-nb",
      label: STRINGS.car.bodyPartNames.GarageVaryN,
      model: "/body/nb/bumper-front/garage-vary-n-nb.glb",
      fits: ["nb"],
    },
    {
      value: "mazdaspeed-a-spec-nb",
      label: STRINGS.car.bodyPartNames.MazdaspeedASpec,
      model: "/body/nb/bumper-front/mazdaspeed-a-spec-nb.glb",
      fits: ["nb"],
    },
    {
      value: "integral-kobe-nb",
      label: STRINGS.car.bodyPartNames.IntegralKobe,
      model: "/body/nb/bumper-front/integral-kobe-nb.glb",
      fits: ["nb"],
    },
    {
      value: "autoexe",
      label: STRINGS.car.bodyPartNames.AutoExe,
      model: "/body/nb/bumper-front/autoexe.glb",
      fits: ["nb"],
    },
    {
      value: "feed",
      label: STRINGS.car.bodyPartNames.Feed,
      model: "/body/nb/bumper-front/feed.glb",
      fits: ["nb"],
    },
    {
      value: "nopro-nb",
      label: STRINGS.car.bodyPartNames.NoPro,
      model: "/body/nb/bumper-front/nopro-nb.glb",
      fits: ["nb"],
    },
    {
      value: "kg-works",
      label: STRINGS.car.bodyPartNames.KGWorks,
      model: "/body/nb2/bumper-front/kg-works.glb",
      fits: ["nb2"],
    },
    {
      value: "mazdaspeed-nb2",
      label: STRINGS.car.bodyPartNames.MazdaspeedNb2,
      model: "/body/nb2/bumper-front/mazdaspeed-nb2.glb",
      fits: ["nb2"],
    },
    {
      value: "autoexe-nb04",
      label: STRINGS.car.bodyPartNames.AutoExeNb04,
      model: "/body/nb2/bumper-front/autoexe-nb04.glb",
      fits: ["nb2"],
    },
    {
      value: "racing-beat-type-1",
      label: STRINGS.car.bodyPartNames.RacingBeatType1,
      model: "/body/na/bumper-front/racing-beat-type-1.glb",
      fits: ["na"],
    },
    {
      value: "pandem-v1-lip",
      label: STRINGS.car.bodyPartNames.PandemV1,
      model: "/body/na/bumper-front/pandem-v1-lip.glb",
      fits: ["na"],
    },
    {
      value: "carbonmiata",
      label: STRINGS.car.bodyPartNames.CarbonMiata,
      model: "/body/nb/bumper-front/carbonmiata.glb",
      fits: NB_SHELL,
    },
    ndPart("bumper-front", "ms-aero", STRINGS.car.bodyPartNames.MSAero),
    ndPart("bumper-front", "charge-speed-nd", STRINGS.car.bodyPartNames.ChargeSpeed),
    ndPart("bumper-front", "garage-vary-nd", STRINGS.car.bodyPartNames.GarageVary),
  ],
  bumperRear: [
    naStockPart("bumper-rear"),
    nbStockPart("bumper-rear"),
    ndStockPart("bumper-rear"),
    { value: "bn", label: STRINGS.car.bodyPartNames.RearBarBN, model: "/body/na/bumper-rear/bn.glb", fits: ["na"] },
    { value: "cut", label: STRINGS.car.bodyPartNames.RearBarCut, model: "/body/na/bumper-rear/cut.glb", fits: ["na"] },
    {
      value: "pitcrew",
      label: STRINGS.car.bodyPartNames.RearBarPitcrew,
      model: "/body/na/bumper-rear/pitcrew.glb",
      fits: ["na"],
    },
    {
      value: "pitcrew-2",
      label: STRINGS.car.bodyPartNames.RearBarPitcrew2,
      model: "/body/na/bumper-rear/pitcrew-2.glb",
      fits: ["na"],
    },
    {
      value: "wings-west",
      label: STRINGS.car.bodyPartNames.WingsWest,
      model: "/body/na/bumper-rear/wings-west.glb",
      fits: ["na"],
    },
    {
      value: "garage-vary-1",
      label: STRINGS.car.bodyPartNames.GarageVary1,
      model: "/body/na/bumper-rear/garage-vary-1.glb",
      fits: ["na"],
    },
    {
      value: "garage-vary-n",
      label: STRINGS.car.bodyPartNames.GarageVaryN,
      model: "/body/na/bumper-rear/garage-vary-n.glb",
      fits: ["na"],
    },
    {
      value: "us-racing-sports",
      label: STRINGS.car.bodyPartNames.USRacingSports,
      model: "/body/na/bumper-rear/us-racing-sports.glb",
      fits: ["na"],
    },
    {
      value: "bomex",
      label: STRINGS.car.bodyPartNames.Bomex,
      model: "/body/na/bumper-rear/bomex.glb",
      fits: ["na"],
    },
    {
      value: "racing-beat",
      label: STRINGS.car.bodyPartNames.RacingBeat,
      model: "/body/na/bumper-rear/racing-beat.glb",
      fits: ["na"],
    },
    {
      value: "veilside",
      label: STRINGS.car.bodyPartNames.VeilSideCombat,
      model: "/body/na/bumper-rear/veilside.glb",
      fits: ["na"],
    },
    {
      value: "nopro-ss",
      label: STRINGS.car.bodyPartNames.NoProSS,
      model: "/body/na/bumper-rear/nopro-ss.glb",
      fits: ["na"],
    },
    {
      value: "le-mans",
      label: STRINGS.car.bodyPartNames.LeMans,
      model: "/body/na/bumper-rear/le-mans.glb",
      fits: ["na"],
    },
    {
      value: "east-bear",
      label: STRINGS.car.bodyPartNames.EastBear,
      model: "/body/na/bumper-rear/east-bear.glb",
      fits: ["na"],
    },
    {
      value: "rs-active-1",
      label: STRINGS.car.bodyPartNames.RSActive1,
      model: "/body/na/bumper-rear/rs-active-1.glb",
      fits: ["na"],
    },
    {
      value: "charge-speed",
      label: STRINGS.car.bodyPartNames.ChargeSpeed,
      model: "/body/nb/bumper-rear/charge-speed.glb",
      fits: NB_SHELL,
    },
    {
      value: "dcuatro-nb",
      label: STRINGS.car.bodyPartNames.DCuatro,
      model: "/body/nb/bumper-rear/dcuatro-nb.glb",
      fits: NB_SHELL,
    },
    {
      value: "garage-vary-n-nb",
      label: STRINGS.car.bodyPartNames.GarageVaryN,
      model: "/body/nb/bumper-rear/garage-vary-n-nb.glb",
      fits: NB_SHELL,
    },
    {
      value: "mazdaspeed-a-spec-nb",
      label: STRINGS.car.bodyPartNames.MazdaspeedASpec,
      model: "/body/nb/bumper-rear/mazdaspeed-a-spec-nb.glb",
      fits: NB_SHELL,
    },
    {
      value: "integral-kobe-nb",
      label: STRINGS.car.bodyPartNames.IntegralKobe,
      model: "/body/nb/bumper-rear/integral-kobe-nb.glb",
      fits: NB_SHELL,
    },
    {
      value: "nopro-nb",
      label: STRINGS.car.bodyPartNames.NoPro,
      model: "/body/nb/bumper-rear/nopro-nb.glb",
      fits: NB_SHELL,
    },
    {
      value: "kg-works",
      label: STRINGS.car.bodyPartNames.KGWorks,
      model: "/body/nb2/bumper-rear/kg-works.glb",
      fits: ["nb2"],
    },
    {
      value: "mazdaspeed-nb2",
      label: STRINGS.car.bodyPartNames.MazdaspeedNb2,
      model: "/body/nb/bumper-rear/mazdaspeed-nb2.glb",
      fits: NB_SHELL,
    },
    ndPart("bumper-rear", "ms-aero", STRINGS.car.bodyPartNames.MSAero),
    ndPart("bumper-rear", "charge-speed-nd", STRINGS.car.bodyPartNames.ChargeSpeed),
    ndPart("bumper-rear", "garage-vary-nd", STRINGS.car.bodyPartNames.GarageVary),
  ],
  fendersFront: [
    NA_STOCK_FENDERS,
    stockPart([...ND_SHELL, ...NB_SHELL]),
    { value: "ak", label: STRINGS.car.bodyPartNames.GuardAK, model: "/body/na/fenders-front/ak.glb", fits: ["na"] },
    {
      value: "lipped",
      label: STRINGS.car.bodyPartNames.GuardLipped,
      model: "/body/na/fenders-front/lipped.glb",
      fits: ["na"],
    },
  ],
  flaresFront: [
    stockPart(),
    {
      value: "n2",
      label: STRINGS.car.bodyPartNames.MazdaspeedN2,
      model: "/body/na/flares-front/n2.glb",
      fits: ["na"],
      needsCutArch: true,
    },
    {
      value: "standard",
      label: STRINGS.car.bodyPartNames.FrontFlare,
      model: "/body/na/flares-front/standard.glb",
      fits: ["na"],
    },
    { value: "ak", label: STRINGS.car.bodyPartNames.FrontFlareAK, model: "/body/na/flares-front/ak.glb", fits: ["na"] },
    {
      value: "pandem-v1",
      label: STRINGS.car.bodyPartNames.PandemV1,
      model: "/body/na/flares-front/pandem-v1.glb",
      fits: ["na"],
      needsCutArch: true,
    },
    {
      value: "carbonmiata",
      label: STRINGS.car.bodyPartNames.CarbonMiata,
      model: "/body/nb/flares-front/carbonmiata.glb",
      fits: NB_SHELL,
      needsCutArch: true,
    },
  ],
  flaresRear: [
    stockPart(),
    {
      value: "n2",
      label: STRINGS.car.bodyPartNames.MazdaspeedN2,
      model: "/body/na/flares-rear/n2.glb",
      fits: ["na"],
      needsCutArch: true,
    },
    {
      value: "standard",
      label: STRINGS.car.bodyPartNames.RearFlare,
      model: "/body/na/flares-rear/standard.glb",
      fits: ["na"],
    },
    { value: "ak", label: STRINGS.car.bodyPartNames.RearFlareAK, model: "/body/na/flares-rear/ak.glb", fits: ["na"] },
    { value: "bl", label: STRINGS.car.bodyPartNames.RearFlareBL, model: "/body/na/flares-rear/bl.glb", fits: ["na"] },
    {
      value: "pandem-v1",
      label: STRINGS.car.bodyPartNames.PandemV1,
      model: "/body/na/flares-rear/pandem-v1.glb",
      fits: ["na"],
      needsCutArch: true,
    },
    {
      value: "carbonmiata",
      label: STRINGS.car.bodyPartNames.CarbonMiata,
      model: "/body/nb/flares-rear/carbonmiata.glb",
      fits: NB_SHELL,
      needsCutArch: true,
    },
  ],
  skirts: [
    naStockPart("skirts"),
    nbStockPart("skirts"),
    ndStockPart("skirts"),
    { value: "ak", label: STRINGS.car.bodyPartNames.SideskirtsAK, model: "/body/na/skirts/ak.glb", fits: ["na"] },
    { value: "bn", label: STRINGS.car.bodyPartNames.SideskirtsBN, model: "/body/na/skirts/bn.glb", fits: ["na"] },
    { value: "fw", label: STRINGS.car.bodyPartNames.SideskirtsFW, model: "/body/na/skirts/fw.glb", fits: ["na"] },
    {
      value: "wings-west",
      label: STRINGS.car.bodyPartNames.WingsWest,
      model: "/body/na/skirts/wings-west.glb",
      fits: ["na"],
    },
    {
      value: "garage-vary-1",
      label: STRINGS.car.bodyPartNames.GarageVary1,
      model: "/body/na/skirts/garage-vary-1.glb",
      fits: ["na"],
    },
    {
      value: "garage-vary-n",
      label: STRINGS.car.bodyPartNames.GarageVaryN,
      model: "/body/na/skirts/garage-vary-n.glb",
      fits: ["na"],
    },
    {
      value: "mazdaspeed-type-2",
      label: STRINGS.car.bodyPartNames.MazdaspeedType2,
      model: "/body/na/skirts/mazdaspeed-type-2.glb",
      fits: ["na"],
    },
    {
      value: "us-racing-sports",
      label: STRINGS.car.bodyPartNames.USRacingSports,
      model: "/body/na/skirts/us-racing-sports.glb",
      fits: ["na"],
    },
    {
      value: "bomex",
      label: STRINGS.car.bodyPartNames.Bomex,
      model: "/body/na/skirts/bomex.glb",
      fits: ["na"],
    },
    {
      value: "racing-beat",
      label: STRINGS.car.bodyPartNames.RacingBeat,
      model: "/body/na/skirts/racing-beat.glb",
      fits: ["na"],
    },
    {
      value: "veilside",
      label: STRINGS.car.bodyPartNames.VeilSideCombat,
      model: "/body/na/skirts/veilside.glb",
      fits: ["na"],
    },
    {
      value: "le-mans",
      label: STRINGS.car.bodyPartNames.LeMans,
      model: "/body/na/skirts/le-mans.glb",
      fits: ["na"],
    },
    {
      value: "east-bear",
      label: STRINGS.car.bodyPartNames.EastBear,
      model: "/body/na/skirts/east-bear.glb",
      fits: ["na"],
    },
    {
      value: "rs-active",
      label: STRINGS.car.bodyPartNames.RSActive,
      model: "/body/na/skirts/rs-active.glb",
      fits: ["na"],
    },
    {
      value: "charge-speed",
      label: STRINGS.car.bodyPartNames.ChargeSpeed,
      model: "/body/nb/skirts/charge-speed.glb",
      fits: NB_SHELL,
    },
    {
      value: "dcuatro-nb",
      label: STRINGS.car.bodyPartNames.DCuatro,
      model: "/body/nb/skirts/dcuatro-nb.glb",
      fits: NB_SHELL,
    },
    {
      value: "garage-vary-n-nb",
      label: STRINGS.car.bodyPartNames.GarageVaryN,
      model: "/body/nb/skirts/garage-vary-n-nb.glb",
      fits: NB_SHELL,
    },
    {
      value: "mazdaspeed-a-spec-nb",
      label: STRINGS.car.bodyPartNames.MazdaspeedASpec,
      model: "/body/nb/skirts/mazdaspeed-a-spec-nb.glb",
      fits: NB_SHELL,
    },
    {
      value: "integral-kobe-nb",
      label: STRINGS.car.bodyPartNames.IntegralKobe,
      model: "/body/nb/skirts/integral-kobe-nb.glb",
      fits: NB_SHELL,
    },
    {
      value: "autoexe",
      label: STRINGS.car.bodyPartNames.AutoExe,
      model: "/body/nb/skirts/autoexe.glb",
      fits: NB_SHELL,
    },
    {
      value: "nopro-nb",
      label: STRINGS.car.bodyPartNames.NoPro,
      model: "/body/nb/skirts/nopro-nb.glb",
      fits: NB_SHELL,
    },
    {
      value: "kg-works",
      label: STRINGS.car.bodyPartNames.KGWorks,
      model: "/body/nb2/skirts/kg-works.glb",
      fits: ["nb2"],
    },
    {
      value: "mazdaspeed-nb2",
      label: STRINGS.car.bodyPartNames.MazdaspeedNb2,
      model: "/body/nb/skirts/mazdaspeed-nb2.glb",
      fits: NB_SHELL,
    },
    ndPart("skirts", "ms-aero", STRINGS.car.bodyPartNames.MSAero),
    ndPart("skirts", "charge-speed-nd", STRINGS.car.bodyPartNames.ChargeSpeed),
    ndPart("skirts", "garage-vary-nd", STRINGS.car.bodyPartNames.GarageVary),
  ],
  roof: [
    naStockPart("roof"),
    nbStockPart("roof"),
    ndStockPart("roof"),
    { value: "oem", label: STRINGS.car.bodyPartNames.RoofOEM, model: "/body/na/roof/oem.glb", fits: ["na"] },
    { value: "pc", label: STRINGS.car.bodyPartNames.RoofPC, model: "/body/na/roof/pc.glb", fits: ["na"] },
    {
      value: "fastback",
      label: STRINGS.car.bodyPartNames.RoofFastback,
      model: "/body/na/roof/fastback.glb",
      fits: ["na"],
    },
  ],
  wing: [
    stockPart(),
    {
      value: "ducktail",
      label: STRINGS.car.bodyPartNames.SpoilerDuck,
      model: "/body/na/wing/ducktail.glb",
      fits: ["na"],
    },
    { value: "lip-1", label: STRINGS.car.bodyPartNames.SpoilerLip1, model: "/body/na/wing/lip-1.glb", fits: ["na"] },
    {
      value: "mazdaspeed-type-2",
      label: STRINGS.car.bodyPartNames.MazdaspeedType2,
      model: "/body/na/wing/mazdaspeed-type-2.glb",
      fits: ["na"],
    },
    {
      value: "us-racing-sports",
      label: STRINGS.car.bodyPartNames.USRacingSports,
      model: "/body/na/wing/us-racing-sports.glb",
      fits: ["na"],
    },
    {
      value: "racing-beat",
      label: STRINGS.car.bodyPartNames.RacingBeat,
      model: "/body/na/wing/racing-beat.glb",
      fits: ["na"],
    },
    {
      value: "veilside",
      label: STRINGS.car.bodyPartNames.VeilSideCombat,
      model: "/body/na/wing/veilside.glb",
      fits: ["na"],
    },
    {
      value: "nopro-ss",
      label: STRINGS.car.bodyPartNames.NoProSS,
      model: "/body/na/wing/nopro-ss.glb",
      fits: ["na"],
    },
    {
      value: "oem-spoiler",
      label: STRINGS.car.bodyPartNames.OEMSpoiler,
      model: "/body/na/wing/oem-spoiler.glb",
      fits: ["na"],
    },
    {
      value: "trap-wing",
      label: STRINGS.car.bodyPartNames.TRAPWing,
      model: "/body/na/wing/trap-wing.glb",
      fits: ["na"],
    },
    {
      value: "rs-active-1",
      label: STRINGS.car.bodyPartNames.RSActive1,
      model: "/body/na/wing/rs-active-1.glb",
      fits: ["na"],
    },
    {
      value: "dcuatro-nb",
      label: STRINGS.car.bodyPartNames.DCuatro,
      model: "/body/nb/wing/dcuatro-nb.glb",
      fits: NB_SHELL,
    },
    {
      value: "tuckin99",
      label: STRINGS.car.bodyPartNames.Tuckin99,
      model: "/body/nb/wing/tuckin99.glb",
      fits: NB_SHELL,
    },
    {
      value: "racing-beat-type-2",
      label: STRINGS.car.bodyPartNames.RacingBeatType2,
      model: "/body/na/wing/racing-beat-type-2.glb",
      fits: ["na"],
    },
    {
      value: "m2-1001-spoiler",
      label: STRINGS.car.bodyPartNames.M21001,
      model: "/body/na/wing/m2-1001-spoiler.glb",
      fits: ["na"],
    },
    {
      value: "pandem-v1-ducktail",
      label: STRINGS.car.bodyPartNames.PandemV1,
      model: "/body/na/wing/pandem-v1-ducktail.glb",
      fits: ["na"],
    },
    ndPart("wing", "ms-aero", STRINGS.car.bodyPartNames.MSAero),
    ndPart("wing", "garage-vary-nd", STRINGS.car.bodyPartNames.GarageVary),
  ],
  headlights: [
    stockPart(),
    {
      value: "pitcrew",
      label: STRINGS.car.bodyPartNames.HeadlightsPitcrew,
      model: "/body/na/headlights/pitcrew.glb",
      fits: ["na"],
    },
  ],
  rack: [
    stockPart(),
    { value: "luggage", label: STRINGS.car.bodyPartNames.Rack, model: "/body/na/rack/luggage.glb", fits: ["na"] },
  ],
  mirrors: [
    naStockPart("mirrors"),
    nbStockPart("mirrors"),
    ndStockPart("mirrors"),
    ...aftermarketMirrors("na", ["na"]),
    ...aftermarketMirrors("nb", NB_SHELL),
  ],
};

const SHELL_MODELS: Record<CarModel, string> = {
  na: "/na_render.glb",
  nb: "/nb_render.glb",
  nb2: "/nb_render.glb",
  nc: "/na_render.glb",
  nd: "/nd_render.glb",
};

export function shellModelPath(model: CarModel): string {
  return SHELL_MODELS[model];
}

// Meshes that hold only the metal a cut arch takes away. Every body file with one uses these names.
export const ARCH_MESH_NAMES: Record<Axle, string> = {
  front: "Miata_Arch_Front",
  rear: "Miata_Arch_Rear",
};

const NB_CUT_ARCHES: Record<Axle, string> = {
  front: "/body/nb/arches/front-cut.glb",
  rear: "/body/nb/arches/rear-cut.glb",
};

const SHELL_CUT_ARCHES: Partial<Record<CarModel, Partial<Record<Axle, string>>>> = {
  na: { rear: "/body/na/arches/rear-cut.glb" },
  nb: NB_CUT_ARCHES,
  nb2: NB_CUT_ARCHES,
};

const FLARE_SLOTS: Record<Axle, BodySlot> = { front: "flaresFront", rear: "flaresRear" };

// Aftermarket parts that are ready to show. Everything else stays defined above but
// hidden, so turning a part on is a one-line change here. Stock is always available.
const RELEASED: Partial<Record<BodySlot, readonly string[]>> = {
  bumperFront: [
    "bn",
    "wings-west",
    "garage-vary-1",
    "garage-vary-n",
    "mazdaspeed-type-2",
    "us-racing-sports",
    "bomex-big-mouth",
    "bomex-2light",
    "m2-1001",
    "racing-beat",
    "veilside",
    "goda",
    "rs-aizawa",
    "nopro-ss",
    "nopro-gt",
    "le-mans",
    "hundred-one",
    "east-bear",
    "oem-lip-a",
    "oem-lip-b",
    "rs-active-1",
    "rs-active-2",
    "rs-active-3",
    "dcuatro",
    "tbo-lip",
    "nue-lip",
    "trap-lip",
    "charge-speed",
    "dcuatro-nb",
    "garage-vary-n-nb",
    "mazdaspeed-a-spec-nb",
    "integral-kobe-nb",
    "autoexe",
    "feed",
    "nopro-nb",
    "kg-works",
    "mazdaspeed-nb2",
    "autoexe-nb04",
    "racing-beat-type-1",
    "ms-aero",
    "charge-speed-nd",
    "garage-vary-nd",
  ],
  bumperRear: [
    "bn",
    "wings-west",
    "garage-vary-1",
    "garage-vary-n",
    "us-racing-sports",
    "bomex",
    "racing-beat",
    "veilside",
    "nopro-ss",
    "le-mans",
    "east-bear",
    "rs-active-1",
    "charge-speed",
    "dcuatro-nb",
    "garage-vary-n-nb",
    "mazdaspeed-a-spec-nb",
    "integral-kobe-nb",
    "nopro-nb",
    "kg-works",
    "mazdaspeed-nb2",
    "ms-aero",
    "charge-speed-nd",
    "garage-vary-nd",
  ],
  skirts: [
    "bn",
    "wings-west",
    "garage-vary-1",
    "garage-vary-n",
    "mazdaspeed-type-2",
    "us-racing-sports",
    "bomex",
    "racing-beat",
    "veilside",
    "le-mans",
    "east-bear",
    "rs-active",
    "charge-speed",
    "dcuatro-nb",
    "garage-vary-n-nb",
    "mazdaspeed-a-spec-nb",
    "integral-kobe-nb",
    "autoexe",
    "nopro-nb",
    "kg-works",
    "mazdaspeed-nb2",
    "ms-aero",
    "charge-speed-nd",
    "garage-vary-nd",
  ],
  wing: [
    "lip-1",
    "mazdaspeed-type-2",
    "us-racing-sports",
    "racing-beat",
    "veilside",
    "nopro-ss",
    "rs-active-1",
    "oem-spoiler",
    "trap-wing",
    "dcuatro-nb",
    "tuckin99",
    "racing-beat-type-2",
    "m2-1001-spoiler",
    "ms-aero",
    "garage-vary-nd",
  ],
  mirrors: [
    "vitaloni-california",
    "vitaloni-california-black",
    "vitaloni-california-chrome",
    "m2-1028",
    "runabout-m2",
    "apr-gt3",
    "corns-v2",
    "jass-classic",
    "vitaloni-baby-turbo",
  ],
};

const isReleased = (slot: BodySlot, part: BodyPart) =>
  part.value === STOCK_BODY_PART || (RELEASED[slot] ?? []).includes(part.value);

export function bodyPartsFor(model: CarModel, slot: BodySlot): readonly BodyPart[] {
  return BODY_PARTS[slot].filter((part) => (!part.fits || part.fits.includes(model)) && isReleased(slot, part));
}

export function slotsWithChoices(model: CarModel): readonly BodySlot[] {
  return BODY_SLOTS.filter((slot) => bodyPartsFor(model, slot).length > 1);
}

export function resolveBodyPart(model: CarModel, slot: BodySlot, value: string): string {
  return bodyPartsFor(model, slot).some((part) => part.value === value) ? value : STOCK_BODY_PART;
}

function fittedPart(model: CarModel, slot: BodySlot, value: string): BodyPart | undefined {
  const resolved = resolveBodyPart(model, slot, value);
  return bodyPartsFor(model, slot).find((part) => part.value === resolved);
}

export function bodyPartModelPath(model: CarModel, slot: BodySlot, value: string): string | null {
  return fittedPart(model, slot, value)?.model ?? null;
}

// The picker's picture of a part, rendered from the same .glb by scripts/render-body-thumbnails.py.
// A slot that is empty on the stock car, such as the spoiler, shows the car without one.
export function bodyPartPicturePath(model: CarModel, slot: BodySlot, part: BodyPart): string {
  if (part.model) return part.model.replace(/^\/body\/(.+)\.glb$/, "/body-thumbs/$1.webp");
  const car = NB_SHELL.includes(model) ? "nb" : model;
  return `/body-thumbs/${car}/${slot}/bare.webp`;
}

/** The panel for an arch that a flare needs cut, or null while the stock arch stays. */
export function cutArchModelPath(model: CarModel, axle: Axle, parts: BodyParts): string | null {
  const flareSlot = FLARE_SLOTS[axle];
  if (!fittedPart(model, flareSlot, parts[flareSlot])?.needsCutArch) return null;
  const fenders = axle === "front" ? fittedPart(model, "fendersFront", parts.fendersFront) : undefined;
  return fenders?.cutArchModel ?? SHELL_CUT_ARCHES[model]?.[axle] ?? null;
}

export function resolveBodyParts(
  model: CarModel,
  parts: Partial<BodyParts>,
  selection?: { slot: BodySlot; value: string },
): BodyParts {
  const requested = selection ? { ...parts, [selection.slot]: selection.value } : parts;
  const resolved = Object.fromEntries(
    BODY_SLOTS.map((slot) => [slot, resolveBodyPart(model, slot, requested[slot] ?? STOCK_BODY_PART)]),
  ) as BodyParts;
  if (selection?.slot === "bumperFront") {
    resolved.headlights = resolved.bumperFront === "pitcrew" ? "pitcrew" : STOCK_BODY_PART;
  }
  if (selection?.slot === "headlights" && resolved.headlights !== "pitcrew" && resolved.bumperFront === "pitcrew") {
    resolved.bumperFront = STOCK_BODY_PART;
  }
  if (resolved.bumperFront === "pitcrew" || resolved.headlights === "pitcrew") {
    resolved.bumperFront = "pitcrew";
    resolved.headlights = "pitcrew";
  }
  if (
    selection &&
    (selection.slot === "rack" || selection.slot === "wing") &&
    resolved[selection.slot] !== STOCK_BODY_PART
  ) {
    resolved.roof = STOCK_BODY_PART;
  }
  if (resolved.roof === "fastback") {
    resolved.rack = STOCK_BODY_PART;
    resolved.wing = STOCK_BODY_PART;
  }
  return resolved;
}
