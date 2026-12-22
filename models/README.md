# NA body customization assets

`na/na-body-customization.blend` is the fitted authoring scene. It contains all
28 source OBJ variants, the fixed NA shell, and separate stock panel collections.
The BN front bumper, rear bumper, and skirts are visible on opening the file.
Toggle the named collections to inspect the other options. The original OBJ
files and `na/bn style kit.blend` remain source references.

The models use the application's existing inch-based chassis coordinates:
Blender X spans the car, +Y points forward, and Z points upward. Object transforms
are baked into mesh coordinates. Do not center individual parts before export.

## Export

From the repository root, with Blender on PATH:

```powershell
blender -b models/na/na-body-customization.blend --python scripts/export-na-body-parts.py -- public
```

The exporter reads `na-parts-manifest.json` and exports every fitted collection,
the fixed shell, and the stock panels. It accepts fitted objects with unit scale.
The app catalog is in `src/constants/bodyParts.ts`; labels live in the strings
module. `public/body/na/` contains the browser-ready GLBs.

## Materials

The OBJ material groups and UV maps are retained. Their referenced MTL files and
image textures were not supplied, so the exports use reconstructed PBR finishes:
body paint, satin black trim, rubber, tinted glazing, amber/clear lenses, and
metallic reflectors. All painted surfaces use `Miata_Paint_ClassicRed`, preserving
the application's paint color and metallic controls. Glass, trim, and lighting
materials keep their authored finish when the body color changes.

## Panel relationships

- Front/rear bumpers, front fenders, and roofs replace their stock panels.
- Skirt GLBs include the stock rocker backing underneath their extensions.
  The raised BN fender mounting tabs are retained over that backing.
- Flares, spoilers, and the luggage rack mount over the retained bodywork.
- Pitcrew headlights and the Pitcrew front bumper are selected together.
- Fastback roofs occupy the trunk surface, so selecting one clears the spoiler
  and luggage rack. Selecting either accessory returns to the stock roof.

These are visual models fitted to this NA shell. The existing fitment physics
and suspension measurements are unchanged.

## Mesh fitting

The aftermarket skins were rebuilt from the source OBJs, with local deformation
at mounting edges and new return faces connecting them to the retained body.
The BN bumper lamps are seated separately. Front fenders extend back to the door
seam; replacement roofs include the stock lower mounting surround. Open wheel
arches, vents and lamp openings remain intentional openings. Panel skins have
thin inward thickness and corrected surface normals. The stock shell is unchanged
by this refitting pass.

The authoring scene is the editable result. To regenerate the mesh fitting into
a separate output folder (this regenerates the aftermarket skins from the OBJs):

```powershell
blender -b --python scripts/refit-na-body-parts.py -- build/na-refit
```

Exported assets are consumed by `src/assets/body/index.ts`. That module privately
owns loading, paint, and disposal. Compatible part selections swap together only
after all replacement files load; a failed replacement leaves the old body intact.
`SceneFitment` owns the body and corners, while React submits a complete snapshot.

Part compatibility is resolved by `resolveBodyParts` when appearance enters the
store, including saved configurations and share links. The UI and renderer read
that same resolved appearance. Old configurations without appearance use stock
parts and the default paint. Appearance includes body parts and paint; wheel
design is saved beside it, and older configurations without one keep the current wheels.

## BN bumper cleanup

`scripts/clean-bn-kit.py` repairs the fitted BN bumpers without changing their design:
it closes the front fender seams, removes folded mounting returns, rounds the exhaust
cutout, and puts dark liners behind the openings. Run it once after the refit script,
which restores the untouched skins; it stops if the kit is already cleaned.

```powershell
blender -b --python scripts/clean-bn-kit.py -- build/bn-clean
```

`scripts/fit-bn-skirts.py` fits the BN side skirts the same way: the ends follow the wheel
arches and the panels beside the door sit flush. The untouched skirt stays in the `.blend`
and every run starts from it, so this one is safe to repeat.

## Wings West W-Type inspired kit

The front lip, rear lip and paired side skirts are newly authored interpretations
of the NA W-Type kit, using the manufacturer's product photos as visual references.
They are not official meshes or dimensionally verified replicas. Each component
is a separate `Wings West W-Type Inspired` choice in the existing selectors.
The bumper exports contain their stock upper sections and running lamps; skirts retain
the original rocker backing. Original glazing, handle and lamp materials remain.
Side markers are rebuilt at the stock positions to follow the new valances, and the
front openings are backed by wire mesh and a dark panel.

Each panel is an outline triangulated in flat coordinates and lifted onto a smooth
surface function sampled from the stock body. Shading normals come from that function,
so shape changes belong in the outline or projection functions, not in the mesh.

The editable collections are `WingsWestFront`, `WingsWestRear`, and
`WingsWestSkirts` in the main authoring scene. The procedural source is
`scripts/build-wings-west.py`; it generates only these new collections and exports.
Regenerate into a separate review directory with:

```powershell
blender -b --python scripts/build-wings-west.py -- build/wings-west
```

The manifest distinguishes these authored models from imported OBJs. The OBJ
refitting script leaves authored collections alone. Exporting the main scene
includes every variant in the manifest, imported and authored, plus the stock parts.

References:
- [Complete kit](https://wingswest.com/products/101184-1990-1998-mazda-miata-w-typ-complete-4pc-kit-fiberglass)
- [Side skirts](https://wingswest.com/products/101181-1990-1998-mazda-miata-w-typ-right-side-skirt-fiberglass)
- [Rear lip](https://wingswest.com/products/101183-1990-1998-mazda-miata-w-typ-rear-lip-fiberglass)

## Garage Vary Type-N inspired kit

The front bumper, side steps and rear bumper are newly authored interpretations of the
Garage Vary Type-N kit for the NA6CE/NA8C (front 4005, side steps 4087, rear 4088),
shaped from the front and rear three-quarter product photos. They are not official
meshes or dimensionally verified replicas. As in those photos, there are no side markers.
The rear bumper file also carries a dark underside and an exhaust, which show through
its open centre.

The editable collections are `GarageVaryFront`, `GarageVaryRear` and `GarageVarySkirts`.
The authored kits share the panel tools in `scripts/kit_panels.py`, and the skirts that
have a panel at the wheels share `scripts/skirt_panels.py`. Regenerate with:

```powershell
blender -b --python scripts/build-garage-vary.py -- build/garage-vary
```

Reference: [T-N three-piece set](https://myjapandirect.com/product/garage-vary-t-n-3p-aero-set-frp-for-mazda-mx-5-miata-na-1990-1997/)

## Stock daisy wheel

`scripts/build-daisy-wheel.py` models the 1990-93 14x5.5 seven-petal alloy, which the
app uses as its default wheel. Its proportions are read from photos of an original, not
measured, and the centre cap carries no Mazda logo. It writes `models/wheels/Daisy.glb`
and `public/Daisy.glb`; run `scripts/render-wheel-thumbnails.py -- Daisy` afterwards to
refresh the picker's picture.

## Mazdaspeed A-Spec Type II and US Racing Sports kits

`scripts/build-mazdaspeed.py` models the period Aero Kit Type II front spoiler, side
skirts and high wing; it had no rear bumper. `scripts/build-us-racing-sports.py` models
that maker's Front Bumper Type 4, rear bumper, side steps and ducktail trunk. The
ducktail is an overlay on the stock lid and covers its brake light.

Both are read from photos rather than measured. Depths and undersides are estimates.
The two skirts share an outline because the real ones do. The US Racing Sports step with a
long scoop, seen in some photos, is the NB part.
Run either as `blender -b --python scripts/<script> -- <output folder>`; runs into the
same folder build on each other, then copy the result over the repository.

## RS Active parts

`scripts/build-rs-active.py` models front spoilers Type I (plain), II (square lamps) and
III (round lamps), the Type I rear bumper and rear spoiler, and the side steps the maker
sold for every type. Sources disagree on which front is II and which is III; this follows
the maker's 2016 list. Type II is read from a single photo. The exhaust tip is filler.

## D'Cuatro front bumper and TBO front lip

`scripts/build-dcuatro.py` models the D'Cuatro (Daytona, Japan) front bumper with its
large round lamps. `scripts/build-tbo-lip.py` models TBO's lip on a copy of the stock
bumper, dropping the few stock faces it hides. No side view of either was found, so
their profiles are estimates.

## Wheel cleanup

The wheels in `public/` are `scripts/split-wheel-parts.py` output with two later passes:
`scripts/round-wheel-rims.py` rebuilds the 24 and 30-sided lips and barrels as round ones,
and `scripts/clean-wheel-faces.py` repairs faces, centre caps and over-long hardware.
Each writes only its own parts, which were then joined into one file per wheel.
Running the splitter again overwrites that work, so both passes have to follow it.
The originals in `models/wheels/` are unchanged.

## Door mirrors

The stock mirrors were part of the fixed shell. `scripts/split-na-stock-mirrors.py` moved
them, face for face, into `Stock • mirrors`, so the shell plus `mirrors/stock.glb` is the
original body. The door skin is whole underneath. The NC, which borrows the NA shell, loads
the same stock file. The script stops if the mirrors are already out.

`scripts/build-vitaloni-mirrors.py` models the Vitaloni Californian (also sold as the
California): one form in body colour, matte black as supplied, and chrome. The foot, hole
spacing, glass and rim follow published sizes; the bowl, arm and hinge are read from product
photos, and the position and tilt from photos of NA and NB cars wearing them. The chrome
finish rests on sellers' listings only, as no photo of a chrome one was found.

```powershell
blender -b --python scripts/split-na-stock-mirrors.py -- build/mirrors
blender -b --python scripts/build-vitaloni-mirrors.py -- build/mirrors
```

References:
- [Four views and foot size](https://shop.arnold-classic.com/en/5997/exterior-mirror-left-original-vitaloni-californian)
- [Glass size and hole spacing](https://www.pegasusautoracing.com/productdetails.asp?RecID=1550)
- [Fitted to an NA8C](https://minkara.carview.co.jp/userid/3313789/car/3031656/10930944/parts.aspx)

## Wheel cleanup

The wheels in `public/` are `scripts/split-wheel-parts.py` output with two later passes:
`scripts/round-wheel-rims.py` rebuilds the 24 and 30-sided lips and barrels as round ones,
and `scripts/clean-wheel-faces.py` repairs faces, centre caps and over-long hardware.
Each writes only its own parts, which were then joined into one file per wheel.
Running the splitter again overwrites that work, so both passes have to follow it.
The originals in `models/wheels/` are unchanged.
