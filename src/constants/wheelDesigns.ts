import type { WheelDesign } from "@/types/wheels";

// Wheel designs are a visual choice layered on top of the fitment geometry:
// every design occupies the same space the default one does, so nothing about
// sizing, positioning or the bounce simulation changes when you switch.
//
// To add one: drop the .glb in public/ and add a line here. Nothing else. The
// fitter measures what it needs off the model itself at load time -- which end
// of the axle carries the face, and where the mounting pad sits -- so a design
// only has to say what it's called and where it lives.
//
// threePiece marks designs built as separate face, lip and barrel held together
// with hardware round the face, so the lip and hardware can take their own
// colours. On every other design they are the same casting as the face.
//
// Labels are the .glb filenames; rename them freely, but leave `value` alone
// once shipped, since it's what gets persisted in the user's browser.
export const WHEEL_DESIGNS = [
  { value: "default", label: "Stock Daisy", model: "/Daisy.glb", threePiece: false },
  { value: "03s", label: "03S", model: "/03S.glb", threePiece: true },
  { value: "33gtr", label: "33GTR", model: "/33GTR.glb", threePiece: false },
  { value: "350z", label: "350Z", model: "/350Z.glb", threePiece: false },
  { value: "bazeria", label: "Bazeria", model: "/Bazeria.glb", threePiece: true },
  { value: "bbsrs", label: "BBSRS", model: "/BBSRS.glb", threePiece: true },
  { value: "be30", label: "BE30", model: "/BE30.glb", threePiece: true },
  { value: "cerberus", label: "Cerberus", model: "/Cerberus.glb", threePiece: true },
  { value: "cr01", label: "CR01", model: "/CR01.glb", threePiece: true },
  { value: "e01", label: "E01", model: "/E01.glb", threePiece: false },
  { value: "e03", label: "E03", model: "/E03.glb", threePiece: true },
  { value: "e05", label: "E05", model: "/E05.glb", threePiece: true },
  { value: "emitz", label: "Emitz", model: "/Emitz.glb", threePiece: true },
  { value: "eurodh", label: "EuroDH", model: "/EuroDH.glb", threePiece: true },
  { value: "fmesh", label: "FMesh", model: "/FMesh.glb", threePiece: true },
  { value: "futura", label: "Futura", model: "/Futura.glb", threePiece: true },
  { value: "g5", label: "G5", model: "/G5.glb", threePiece: true },
  { value: "hayashi", label: "Hayashi", model: "/Hayashi.glb", threePiece: false },
  { value: "501", label: "HRE 501", model: "/501.glb", threePiece: true },
  { value: "jilba", label: "Jilba", model: "/Jilba.glb", threePiece: true },
  { value: "lm", label: "LM", model: "/LM.glb", threePiece: true },
  { value: "lmgt4", label: "LMGT4", model: "/LMGT4.glb", threePiece: false },
  { value: "longchamps", label: "Longchamps", model: "/Longchamps.glb", threePiece: true },
  { value: "meisters", label: "Meisters", model: "/Meisters.glb", threePiece: true },
  { value: "minerva", label: "Minerva", model: "/Minerva.glb", threePiece: true },
  { value: "minilite", label: "Minilite", model: "/Minilite.glb", threePiece: false },
  { value: "mk1", label: "Mk1", model: "/Mk1.glb", threePiece: true },
  { value: "mk2", label: "Mk2", model: "/Mk2.glb", threePiece: true },
  { value: "mk3", label: "Mk3", model: "/Mk3.glb", threePiece: true },
  { value: "model5", label: "Model5", model: "/Model5.glb", threePiece: false },
  { value: "monoblock", label: "Monoblock", model: "/Monoblock.glb", threePiece: false },
  { value: "ms01", label: "MS-01", model: "/MS01.glb", threePiece: false },
  { value: "nt03", label: "NT03", model: "/NT03.glb", threePiece: false },
  { value: "oni", label: "Oni", model: "/Oni.glb", threePiece: true },
  { value: "orden", label: "Orden", model: "/Orden.glb", threePiece: true },
  { value: "p1", label: "P1", model: "/P1.glb", threePiece: false },
  { value: "phantom", label: "Phantom", model: "/Phantom.glb", threePiece: false },
  { value: "phonedial", label: "Phone Dial", model: "/PhoneDial.glb", threePiece: true },
  { value: "rb02", label: "RB-02", model: "/RB02.glb", threePiece: true },
  { value: "revo", label: "Revo", model: "/Revo.glb", threePiece: false },
  { value: "rgtsc", label: "RGTSC", model: "/RGTSC.glb", threePiece: false },
  { value: "riverge", label: "Riverge", model: "/Riverge.glb", threePiece: false },
  { value: "rpf1", label: "RPF1", model: "/RPF1.glb", threePiece: false },
  { value: "rswata", label: "RSWata", model: "/RSWata.glb", threePiece: false },
  { value: "rswata4", label: "RSWata4", model: "/RSWata4.glb", threePiece: false },
  { value: "rturbo", label: "RTurbo", model: "/RTurbo.glb", threePiece: false },
  { value: "ryvers", label: "Ryvers", model: "/Ryvers.glb", threePiece: true },
  { value: "shadow", label: "Shadow", model: "/Shadow.glb", threePiece: false },
  { value: "shak", label: "Shak", model: "/Shak.glb", threePiece: false },
  { value: "sp1", label: "SSR SP1", model: "/sp1.glb", threePiece: true },
  { value: "stockies2", label: "stockies2", model: "/stockies2.glb", threePiece: false },
  { value: "advan", label: "Super Advan", model: "/superadvan.glb", threePiece: false },
  { value: "svt1", label: "SVT1", model: "/SVT1.glb", threePiece: false },
  { value: "swirlies", label: "Swirlies", model: "/Swirlies.glb", threePiece: false },
  { value: "tcii", label: "TCII", model: "/TCII.glb", threePiece: false },
  { value: "te37v", label: "TE37V", model: "/TE37V.glb", threePiece: false },
  { value: "vienna", label: "Vienna", model: "/Vienna.glb", threePiece: true },
  { value: "vskf", label: "VSKF", model: "/VSKF.glb", threePiece: true },
  { value: "vsxx", label: "VSXX", model: "/VSXX.glb", threePiece: true },
  { value: "wch", label: "WCH", model: "/WCH.glb", threePiece: false },
  { value: "wm1", label: "WM1", model: "/WM1.glb", threePiece: true },
  { value: "xc8", label: "XC8", model: "/XC8.glb", threePiece: false },
  { value: "xd9", label: "XD9", model: "/XD9.glb", threePiece: false },
  { value: "xt7", label: "XT7", model: "/XT7.glb", threePiece: false },
  { value: "yayoi", label: "Yayoi", model: "/Yayoi.glb", threePiece: false },
] as const;

export const DEFAULT_WHEEL_DESIGN: WheelDesign = "default";

export function isThreePiece(design: WheelDesign): boolean {
  return WHEEL_DESIGNS.find((d) => d.value === design)?.threePiece ?? false;
}

// The picker's picture of a design, rendered from the same .glb by
// scripts/render-wheel-thumbnails.py. null when a design has no model.
export function wheelThumbnailPath(design: WheelDesign): string | null {
  const model = wheelModelPath(design);
  return model && model.replace(/^\/(.+)\.glb$/, "/wheel-thumbs/$1.webp");
}

// null when a design has no model, which leaves the plain placeholder showing.
export function wheelModelPath(design: WheelDesign): string | null {
  return WHEEL_DESIGNS.find((d) => d.value === design)?.model ?? null;
}
