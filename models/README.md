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

Then run `python3 scripts/cut-na-arches.py public`, which prepares the wheel arches (see below).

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

## Pictures in the part picker

`scripts/render-body-thumbnails.py` renders the picture of every bumper, skirt, spoiler and mirror from
its `.glb` into `public/body-thumbs/`. Run it for each new or changed part, or a test will fail for a
missing one. It needs Blender and ImageMagick.

```powershell
blender -b --python-exit-code 1 --python scripts/render-body-thumbnails.py -- na/bumper-front/bn nb/skirts
```

## Cut arches for wide flares

Flares wider than the stock fender need the metal under them cut away, or a low, wide tire goes through
it. `scripts/cut-na-arches.py` moves the arch triangles of `fenders-front/stock.glb` and `na_render.glb`
into meshes named `Miata_Arch_Front` and `Miata_Arch_Rear`, without touching a vertex, and writes
`body/na/arches/front-cut.glb` and `rear-cut.glb`: the same metal cut open, with a dark wheelhouse behind.
It is safe to repeat.

A flare asks for them with `needsCutArch: true` in `src/constants/bodyParts.ts`. The app then hides the
stock arch and loads the panel; otherwise the panels are never downloaded. The cut is in
`scripts/arch_curves.py`, and a flare's body edge must stay outside it. Bumpers and skirts carry the arch's
lower ends and are not cut. A front fender without a `cutArchModel` keeps its own arch.

The NB1 and NB2 share a shell that carries its front fenders, so `scripts/cut-nb-arches.py` splits both
arches off `nb_render.glb` and writes `body/nb/arches/`. Run it whenever `split-nb-body.py` has written the
shell, or flares will leave the stock arches in place. The work both scripts do is in `scripts/wheel_arches.py`.

```powershell
python3 scripts/cut-na-arches.py public
python3 scripts/cut-nb-arches.py public
```

## Mazdaspeed N2 style flares

`scripts/build-n2-flares.py` draws the NA's bolt-on flares from photos of CarbonMiata's Mazdaspeed N2 style set:
50 mm wider per side, painted with the body, on the cut arches above. It fits their edges to the shell, stock
fender, bumpers and skirts in `public`, so run it after `cut-na-arches.py` whenever one of those changes.
`flare_panels.py` holds the shared shapes for later kits.

```powershell
python scripts/build-n2-flares.py public
```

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
is a separate `WW Inspired` choice in the existing selectors.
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

## Garage Vary Type I inspired kit

`scripts/build-garage-vary-type-1.py` models the T-1 front bumper (4001), T-1 side steps and
the Stylish rear bumper (4010) the maker shows with them, for the NA6CE/NA8C. Cameras were
fitted to the maker's and owners' photos, and points seen in several of them triangulated, so
outlines and heights follow the photos closely; the depth of the mouth's tray and the side
step's groove are estimates. The stock nose and its lamps are kept, and there is no side
marker. The tail pipe is filler. The collections are `GarageVary1Front`, `GarageVary1Rear`
and `GarageVary1Skirts`.

```powershell
blender -b --python-exit-code 1 --python scripts/build-garage-vary-type-1.py -- build/garage-vary-1
```

References: [front](https://vary.co.jp/?pid=100237343), [side steps](https://vary.co.jp/?pid=100237366),
[rear](https://vary.co.jp/?pid=100237370)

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

## Bomex inspired kit

`scripts/build-bomex.py` models the Bomex (Saitama, Japan) Big Mouth and 2Light front bumpers,
the side steps and the rear under spoiler. Cameras were fitted to owners' photos by the stock
lamps and body lines, and points seen in several photos were triangulated. Both fronts keep the
stock nose and turn signals and, like every car found, have no side markers. The 2Light's round
lamps sit where three photos put them, but their insides are a guess. The under spoiler is a
thin skin stuck on below the stock rear bumper's crease line. It was built from one photo of
the right rear, so its middle and its hidden sidelights follow a Japanese car; the tail pipe is
filler. The collections are `BomexBigMouth`, `Bomex2Light`, `BomexSkirts` and `BomexRear`.

```powershell
blender -b --python-exit-code 1 --python scripts/build-bomex.py -- build/bomex
```

References: [Big Mouth](https://minkara.carview.co.jp/userid/690631/car/588502/9971194/parts.aspx),
[2Light](https://minkara.carview.co.jp/userid/529735/car/460873/9219905/parts.aspx),
[2Light, black car](https://miatafied.com/projects/posts/exterior/miata-na-aftermarket-front-bumper-gallery/)

## M2 1001 inspired front

`scripts/build-m2-1001.py` models the front of the M2 1001 "Cafe Racer" (1991, 300 cars): a
smile shaped mouth between two big round fog lamps, below the stock nose and turn signals. Six
photos of genuine cars were fitted to the stock lamps and body lines. The fog lamps' size, place
and depth come from both sides of all six; the mouth's hollow and the crease behind the lamps
come from bare photos of Garage Hundred One's reprint. The rim has the seat for the clear cover,
but the cover itself is left out. There are no side markers, as on the real car. The collection
is `M21001`.

```powershell
blender -b --python-exit-code 1 --python scripts/build-m2-1001.py -- build/m2-1001
```

References: [1991 press car](https://web.motormagazine.co.jp/_ct/17354586),
[owner's car](https://gazoo.com/ilovecars/lifestyle/im24toyama/24/03/01/roadster/),
[S&S Hayashi](https://cars.ss-hayashi.jp/m2/),
[reprint](https://buypartsfromjapan.com/products/garage-hundred-one-m2-1001-front-bumper-for-mazda-miata-mx5-na)

## M2 1001 inspired trunk spoiler

`scripts/build-m2-1001-spoiler.py` builds the low strip along the 1001's trunk lid, which M2's spec
sheet lists as Mazda's "B type" spoiler; `oem-spoiler` is the floating one. It is measured from a
dealer's five photos of one car, with a camera fitted to each. It rises to a crisp lip above the
stock brake light, and its pointed tips run past the lid's gaps onto the quarter panels. The
collection is `M21001Spoiler`; the value is `m2-1001-spoiler`, because `build_kit` replaces every
part that shares a value.

```powershell
blender -b --python-exit-code 1 --python scripts/build-m2-1001-spoiler.py -- build/m2-1001-spoiler
```

References: [the car](https://einkraft.co.jp/site/zaiko/?pt=detail&zc=100200000000016),
[an owner's 1001](https://minkara.carview.co.jp/userid/801187/blog/38436722/),
[spec sheet](https://cars.ss-hayashi.jp/m2/).

## Racing Beat Type II kit

`scripts/build-racing-beat.py` builds the nose, rear bumper, lower side skirts and Type I rear
wing, measured from the maker's photos by fitting each camera to the car's lights. The nose
keeps the stock turn signals where `stock.glb` has them and rebuilds the side markers in its own
skin. The rear bumper keeps the stock ledge and sidelight position; it ends higher than the stock
one, so a dark sheet closes the view to the car's floor. The wing's ends rest on the quarter
panels and two feet stand on the lid.

```powershell
blender -b --python-exit-code 1 --python scripts/build-racing-beat.py -- build/racing-beat
```

## Racing Beat Type II rear wing

`scripts/build-racing-beat-type-2-wing.py` builds part 57102, the NB wing adapted to the NA: one
crescent blade whose ends come down onto the body, on two slim feet. It is measured from the
maker's one photo of it on an NA; the end's profile also follows a side view on an NB. The ends
overhang the quarter panels at the back with a gap below them, as in the photo. The blade's top
and the far side of the feet are not visible there and are estimates. The collection is
`RacingBeatType2Wing`.

```powershell
blender -b --python-exit-code 1 --python scripts/build-racing-beat-type-2-wing.py -- build/racing-beat-type-2-wing
```

References: [on the NA](https://www.gomiata.com/rabetyiimire.html),
[on the NB](https://www.gomiata.com/racbeatrearw1.html).

## Racing Beat Type I nose

`scripts/build-racing-beat-type-1.py` builds part 57100, a half shell over the stock nose with a
round driving lamp in each end of its mouth and a brake slot in each corner. Three of the maker's
photos of one car were fitted together to the stock lamps, side markers and shared points. It
keeps the stock turn signals and rebuilds the side markers in its own skin. The lamps are in all
three photos, so they are part of it here; the badge above the mouth is left out. How deep the
mouth and slots run behind the skin is an estimate. The collection is `RacingBeatType1Front`.

```powershell
blender -b --python-exit-code 1 --python scripts/build-racing-beat-type-1.py -- build/racing-beat-type-1
```

Reference: [Type I nose](https://www.gomiata.com/racbeattypin.html).

## VeilSide, Goda and RS Aizawa parts

`scripts/crease_panels.py` holds what these three share: skins with real openings, crisp creases, and
the stock nose's surface carried across its lamp holes.

`scripts/build-veilside.py` builds the VeilSide Combat Model front, side steps, rear under spoiler
and trunk spoiler. The front replaces the whole nose: the stock lamps move below the old groove,
sitting as deep in the new skin as in the stock one. No photo shows the middle of the rear spoiler
clearly, so the plain valance and tail pipe there are estimates.

`scripts/build-goda.py` builds Goda Bankin's front and `scripts/build-rs-aizawa.py` RS Aizawa's,
with its nose duct. Both keep the stock lamps. The Aizawa car's splitter and overfenders are left
out, so its front meets the stock fenders.

```powershell
blender -b --python-exit-code 1 --python scripts/build-veilside.py -- build/veilside
blender -b --python-exit-code 1 --python scripts/build-goda.py -- build/goda
blender -b --python-exit-code 1 --python scripts/build-rs-aizawa.py -- build/rs-aizawa
```

## East Bear Master Piece kit

`scripts/build-east-bear.py` builds the front bumper, side skirts and rear bumper of East Bear
Sports' "Master Piece" kit (2007, maker closed). Cameras were fitted to the stock lamps and body
lines in seven photos of the maker's demo cars and one owner's car. The stock turn signals stay
where `stock.glb` has them; the stock groove is taken out between the front corners, where the
nose runs smoothly down to a stepped brow. Like the Japanese cars, the bumpers have no side
markers. How far the brow falls back, how far the lips turn out and the depth of the plate's
hollow are estimates. The demo cars wear different wings, so none is included. The collections
are `EastBearFront`, `EastBearSkirts` and `EastBearRear`.

```powershell
blender -b --python-exit-code 1 --python scripts/build-east-bear.py -- build/east-bear
```

References: [REV9](https://rev9autosport.com/east-bear-master-piece-side-skirts.html),
[demo car](https://www.instagram.com/p/DMUUvQWO9dY/),
[owner's car](https://www.instagram.com/p/C__DAmEtpd8/)

## Eunos shop options and TRAP trunk wing

`scripts/build-factory-options.py` builds three parts from Mazda's Eunos Roadster option
catalogue: front air dam skirts A and B, under the whole stock bumper, and the floating trunk
spoiler. Skirt B has the same cut scoops as the US R package lip, so it carries that name and
also follows Moss's photo of the reproduction. Skirt A was only found in one small catalogue
photo; its face and recess depth are estimates. The spoiler's outline comes from cameras fitted
to three cars' lamps, its section and underside partly from the family look. The collections are
`OemLipA`, `OemLipB` and `OemSpoiler`.

`scripts/build-trap-wing.py` builds TRAP's flat, steeply pitched wing on two legs, collection
`TrapWing`, from one rear three-quarter photo; its top face is not visible there. The real one
is seen in black on every car, but here it takes the body colour like `trap-lip`.
`scripts/wing_parts.py` holds the lofts and lid seats both share.

```powershell
blender -b --python-exit-code 1 --python scripts/build-factory-options.py -- build/factory-options
blender -b --python-exit-code 1 --python scripts/build-trap-wing.py -- build/trap-wing
```

References: [option catalogue](https://www.instagram.com/p/DJSM59HBH-D/),
[R package lip](https://mossmiata.com/1990-1997-mx-5-miata/900-969-r-package-front-air-dam),
[TRAP wing](https://www.instagram.com/p/DBpBXQ7T2rx/)

## Pandem V1 inspired front lip

`scripts/build-pandem-lip.py` keeps the stock bumper, with its mouth and turn signals, and rivets a lip
over its lower half. It is measured from the sellers' photos of one car, with a camera fitted to each. The
lip starts under the mouth, climbs to a pointed strap behind each turn signal and folds out into a thin
blade that is widest at the wheels. The vents and the black plate on that car are its owner's, so they are
left out. The sheet and bolt tools it shares with the ducktail are in `scripts/riveted_panels.py`. The
collection is `PandemV1Front`; the value is `pandem-v1-lip`, because `build_kit` replaces every part that
shares a value.

```powershell
blender -b --python-exit-code 1 --python scripts/build-pandem-lip.py -- build/pandem-lip
```

References: [the seller's page](https://www.rocketbunnypandem.com/products/rocket-bunny-racing-v1-0-mazda-na-mx-5-miata-duck-wing-1989-1997),
[GReddy's page](https://www.greddy.com/products/17040220).

## Pandem V1 inspired ducktail

`scripts/build-pandem-ducktail.py` builds the tall riveted spoiler on the trunk lid's rear edge. It is
measured from the sellers' photos of one car, with a camera fitted to each. Its flat ends stand on the
quarter panels just above the lamps, the rear face is a panel sunk inside a border, and it covers the third
brake light, as the real one does. The thin black lip above it in some photos is not part of the kit. The
sheet and bolt tools are in `scripts/riveted_panels.py`. The collection is `PandemV1Ducktail`; the value is
`pandem-v1-ducktail`, because `build_kit` replaces every part that shares a value.

```powershell
blender -b --python-exit-code 1 --python scripts/build-pandem-ducktail.py -- build/pandem-ducktail
```

References: [the seller's page](https://www.rocketbunnypandem.com/products/rocket-bunny-racing-v1-0-mazda-na-mx-5-miata-duck-wing-1989-1997),
[GReddy's page](https://www.greddy.com/products/17040220).

## Pandem V1 inspired overfenders

`scripts/build-pandem-flares.py` builds the riveted front and rear overfenders with the tools in
`scripts/flare_panels.py`, over the arches `scripts/cut-na-arches.py` cuts. The outlines, the seven bolts a
side and the reach are measured from the sellers' photos of one car, with a camera fitted to each. A round
bubble rises from the riveted edge to a crisp fold and a flat band along the wheel edge, which stands up to
36.8 inches from the car's middle at the front and 37.7 at the rear. The rear outline is up to an inch
higher than the real one, so that it covers the shared cut. The kit has no skirts: the feet are shaped for
the stock ones, and the others cover the feet's lower ends. The value is `pandem-v1` in both flare slots.

```powershell
python3 scripts/build-pandem-flares.py public
```

References: [the seller's page](https://www.rocketbunnypandem.com/products/rocket-bunny-racing-v1-0-mazda-na-mx-5-miata-duck-wing-1989-1997),
[GReddy's page](https://www.greddy.com/products/17040220).

## Le Mans kit and 101 Narrow front bumper

`scripts/build-le-mans.py` builds the nose, side sills and rear bumper of the "Finish Line" dealer
kit worn by Mazda UK's 24 MX-5 Le Mans cars of 1991, without their livery. It is measured from
eight photos of one car, by fitting each camera to the car's lights and body lines. The nose keeps
the stock turn signals and side markers. The rear bumper has that car's single
round exhaust tip, but red sidelights like the other kits where the car's are amber, and no rear
fog lamp.

`scripts/build-hundred-one.py` builds a front bumper after Garage Hundred One's "Narrow", from the
shop's photos of the bare bumper and of one car wearing it. It has no side markers, and the black
splitter on that car isn't part of it. The photos show no side view, so the corner's depth is an
estimate. Unlike the M2 1001 front, its mouth reaches almost to the corners and falls in a painted
scoop, and it has brake ducts where the 1001 has fog lamps.

Both scripts share `scripts/nose_panels.py`, which cuts scooped openings into a bumper skin.

```powershell
blender -b --python-exit-code 1 --python scripts/build-le-mans.py -- build/le-mans
blender -b --python-exit-code 1 --python scripts/build-hundred-one.py -- build/hundred-one
```

References:
- [1991 Le Mans edition photos](https://supercarnostalgia.com/blog/mazda-mx5-le-mans-special-edition-for-sale-uk)
- [Garage Hundred One "Narrow"](https://buypartsfromjapan.com/products/garage-hundred-one-narrow-front-bumper-for-mazda-miata-mx5-na)

## NoPro parts

`scripts/build-nopro.py` builds the 1998 S/S nose, vented rear bumper and ducktail, and the GT
front, measured from photos by fitting each camera to the car's lights (Roadster Index posts
DKugSuNxqc-, DMibJ40xWuY and DO095zOEd6D). The noses keep the stock turn signals and have no side
markers, like the photo cars. The S/S skins run up over the stock molding line and dip under the
paint there. The GT photo car is wide, so its corners are drawn in to meet the stock fenders. The
ducktail follows the lid and carries its own brake lens, because it covers the stock one.
Undersides, the depth inside the openings and the ducktail's front edge are estimates.

```powershell
blender -b --python-exit-code 1 --python scripts/build-nopro.py -- build/nopro
```

## D'Cuatro front bumper and TBO front lip

`scripts/build-dcuatro.py` models the D'Cuatro (Daytona, Japan) front bumper with its
large round lamps. `scripts/build-tbo-lip.py` models TBO's lip on a copy of the stock
bumper, dropping the few stock faces it hides. No side view of either was found, so
their profiles are estimates.

## NUE and TRAP front lips

`scripts/build-street-lips.py` models two lips sold for the NA and shown on its stock bumper,
which stays whole here, lamps included. NUE's is a deep apron from arch to arch with an open
scoop under the mouth; TRAP's is a thin blade riveted below the mouth, built as the 100 mm
size. Cameras fitted to the stock lamps in the seller's photos gave the outlines, drop and
reach; TRAP's four cars differ by about an inch, so its reach is an average. The rounding
where NUE's scoop meets its sides is estimated. The collections are `NueLip` and `TrapLip`.

```powershell
blender -b --python-exit-code 1 --python scripts/build-street-lips.py -- build/street-lips
```

References: [NUE](https://rev9autosport.com/nue-front-lip-3254.html),
[TRAP](https://rev9autosport.com/trap-front-lip.html),
[both on cars](https://miatafied.com/projects/posts/exterior/miata-na-aftermarket-front-bumper-gallery/)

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

## Six more inspired mirrors

`scripts/build-na-mirrors.py` models the M2 1028, Runabout M2, APR GT3 on R Theory bases,
Car Make Corn's V2, Jass Classic Racing and Vitaloni Baby Turbo mirrors. The Runabout and
Corn's are chrome; the others take the body colour, with black feet on the APR and Baby Turbo.
The Baby Turbo's glass and base follow Moss's size sheet and the APR's glass its published
5.5 inch width. Everything else is read from product photos and photos of the mirrors on NA
doors. `scripts/mirror_parts.py` holds the lofts, finishes and door mount shared with the
Vitaloni Californian.

```powershell
blender -b --python-exit-code 1 --python scripts/build-na-mirrors.py -- build/mirrors
```

References: [M2 1028](https://rev9autosport.com/rev9-oe-style-1028-mirrors.html),
[Runabout M2](https://rev9autosport.com/runabout-m2-mirrors.html),
[APR GT3 on an NA](https://www.topmiata.com/product/rtheory-motorsports-carbon-fiber-mirrors/),
[Corn's V2](https://miatafied.com/projects/posts/exterior/car-make-corns-retro-mirrors-v2/),
[Jass](https://www.jassperformance.com/shop/Mazda-mx5/racing-style-side-mirrors),
[Baby Turbo sizes](https://mossmotors.com/media/instructions/165-350.pdf)

## NB body

`models/nb/nb-body-original.glb` is the untouched one-piece NB body. `scripts/split-nb-body.py`
cuts it into `public/nb_render.glb`, the fixed shell, and a stock part each for the bumpers,
side skirts, mirrors and hardtop in `public/body/nb/`.

The original has only 4,264 triangles, which showed as facets and kinked reflections.
`scripts/nb_smooth.py`, which the split runs first, rebuilds it with about ten times as many.
Panel gaps, lamp surrounds and window frames stay sharp, and arches and outlines become curves.
The surface stays within .16 in of nine out of ten original vertices and .5 in of all of them;
between them, where large flat triangles stood for a rounded side, it bulges up to .65 in.
Both sides are exact mirror images.
The split names the creases that must stay sharp although they turn little: the ledge along the
trunk lid, the line at handle height, the rim around the hardtop's foot, its lip over the rear
window and the windshield pillar. It also keeps the licence plate's panel truly flat. The original
has no seam between the hardtop and the windshield frame, so the split presses a groove in there.

- Front bumper: the bottom of the hood's shut line, under the headlight lenses, then level
  along the fender to the wheel arch. The headlights stay on the body.
- Rear bumper: under the trunk lid, the bottom of the gap around the tail lights, then along
  the quarter panel to the arch. The plate recess goes with the bumper, the lights stay.
- Side skirts: the crease below the door, arch to arch, down to the floor.
- Hardtop: the windshield header, the door glass and its foot on the rear deck. It is never
  offered as removable, because the car has no interior to show.

Every NB and NB2 part is fitted to this surface, so rebuild them all after changing the split or
the smoothing: the NB2's front bumper first, then the kits and mirrors below in any order.

Dark sheets close the bumper and skirt openings inside the car, and door skin closes the
openings under the mirrors. They can't be seen with the stock parts on.

`scripts/build-nb-mirrors.py` builds the NA's aftermarket mirrors again for the NB. The top
of this door is a shelf with a sharp edge, where the NA's is round, so a mirror in its NA
position would straddle the edge. The feet lie flat on the shelf, over the stock mirror's
base, and the heads stay level. Rerun it after changing an NA mirror.

```powershell
python3 scripts/split-nb-body.py public
blender -b --python-exit-code 1 --python scripts/build-nb-mirrors.py -- public
```

`scripts/build-charge-speed-nb.py` builds Charge Speed's half-spoiler set for the NB1. The front and rear
are thin shells over the lower half of the stock bumpers, as the real ones are; the skirts lie
over the stock sill, which is darkened where it hangs in their shadow. Heights are measured from
the maker's front and rear three-quarter photos, with their cameras fitted to the stock lamps.
How far the parts stand out is an estimate, and the exhaust notch has no pipe because the car has none.

```powershell
blender -b --python-exit-code 1 --python scripts/build-charge-speed-nb.py -- public
```

References: [Charge Speed's yellow car and catalogue](https://www.instagram.com/p/DRr5okwkX-D/)

`scripts/build-dcuatro-nb.py` models the D'Cuatro kit for the NB1: front bumper, side skirts,
rear half spoiler and the wing that wraps the trunk lid. Cameras fitted to the lamps and lid in
photos of one car wearing it gave the outlines. The front keeps the stock nose down to its widest
line, so the lamps and hood meet it as they do on the stock car; the rear and skirts sit over the
stock parts. The wing is seated on the NB's own lid and quarter panels, with a recess around the
stud on each side. The skirts come from one magazine photo, and no straight side view was found,
so their depth and the front's reach are estimates. The exhaust cut-out is left out, because the
NB has no exhaust to show.

```powershell
blender -b --python-exit-code 1 --python scripts/build-dcuatro-nb.py -- public
```

References: [full kit](https://www.instagram.com/p/C_qc6yhNf_5/),
[the maker's car in primer](https://www.instagram.com/p/C-SUtAaiHmt/)

`scripts/build-vary-nb.py` models a Garage Vary Type-N inspired front bumper, side steps and
rear bumper for the NB1. The front and rear keep the stock bumper down to a level cut just under
the lamps, so every seam is the stock one, and the new skin carries on from its surface. The
shape is triangulated from photos of the maker's car and three owners' cars; the undersides, the
inside of the rear opening and the exhaust tip are estimated.

```powershell
blender -b --python-exit-code 1 --python scripts/build-vary-nb.py -- public
```

References: [front](https://vary.co.jp/?pid=101546211), [side steps](https://vary.co.jp/?pid=101546223),
[rear](https://vary.co.jp/?pid=101546236), [white NB](https://www.instagram.com/p/DDKjjpfSwfp/),
[silver NB](https://www.instagram.com/p/DDVXPCOyByE/), [green NB](https://www.instagram.com/p/DNJfKImRzJ1/)

### Mazdaspeed A-Spec and Integral Kobe

`scripts/build-aspec-nb.py` and `scripts/build-integral-kobe-nb.py` each author a front, side
skirts and a rear for the NB1. The fronts and rears go over the stock bumpers, which stay
underneath, so the headlights keep their stock edges. `scripts/nb_addons.py` holds what both
scripts share. Each photo's camera was fitted to the NB's lamps and the outlines measured from it.

- A-Spec: from Mazdaspeed's brochure photos. The front laps over the lower lip of the stock
  mouth, and its two corner blades stop short of the middle in raked ends. The rear skirt's
  bottom edge and tailpipe notch are read from small photos. The kit's wing and headlight
  bezels are not modelled.
- Integral Kobe: from a 1998 magazine feature. Two ridges cross the front, two blades cross
  under each door, and the rear's lower edge arches up between the wheels, where the stock
  bumper is cut away. The car's loose riveted winglets are left off.

```powershell
blender -b --python-exit-code 1 --python scripts/build-aspec-nb.py -- public
blender -b --python-exit-code 1 --python scripts/build-integral-kobe-nb.py -- public
```

References: [A-Spec brochure](https://www.instagram.com/p/DJJ7OeMpzRR/),
[A-Spec rear and details](https://www.roadster.blog/2013/06/roadster-shop-options.html),
[Integral Kobe](https://www.instagram.com/p/DG3cBlPv54R/)

### NB2 body

`scripts/build-nb2-body.py` builds the 2001-2005 NB2's stock front bumper and writes
`public/body/nb2/bumper-front/stock.glb`. The NB2 shares everything else with the NB1: its shell,
headlights, tail lights, skirts, rear bumper, hardtop and mirrors. Run it again after splitting
the NB body.

The bumper is a new smooth skin on the NB1 bumper's seam, with the smiling mouth, fog lights in
scoops and the folds below the lamps. The mouth is left open, without the real car's crossbars,
and the side markers are left off, as on the NB1.

The mouth and fog lights are measured from a head-on photo, with its camera fitted
to the lamps, hood line and windshield. How far the lip and the folds stand out is an estimate.

```powershell
blender -b --python-exit-code 1 --python scripts/build-nb2-body.py -- public
```

References: [blue 2003](https://www.hagerty.com/marketplace/auction/2003-mazda-mx-5/5e6a56d2-fa93-406a-b6c1-6c4196e906c6),
[green 2001](https://www.hagerty.com/marketplace/auction/2001-mazda-miata/61e9b061-1dfd-4663-8538-e5fb905f9af0),
[silver 1999 NB1](https://www.hagerty.com/marketplace/auction/1999-mazda-mx-5-miata/3ecfd077-e9e1-4489-a608-89b095694462)

`scripts/build-autoexe-nb.py` builds AutoExe's NB1 front, with its fog lamps in round pods, and
its side skirts. Everything comes from one brochure photo of the maker's car, so depths are
estimates. The skirts' upper edges follow this body's door, which reaches lower than the real one
does in that photo. The car's rear wing is left out: the photo shows only its front edge and one end.

```powershell
blender -b --python-exit-code 1 --python scripts/build-autoexe-nb.py -- public
```

Reference: [AutoExe's red demo car](https://www.instagram.com/p/DN51yaCjojU/)

`scripts/build-feed-nb.py` builds FEED's AFFLUX front spoiler for the NB1, a half spoiler over
the lower part of the stock bumper. Two photos of one car were fitted to the stock lamps, badge
and mouth. How far it stands out is an estimate, because both photos look from the car's right
front. That car has a second, upper slot on its right side only, and so does this part.
`scripts/nb_half_spoiler.py` holds the skin that this and the AutoExe front share.

```powershell
blender -b --python-exit-code 1 --python scripts/build-feed-nb.py -- public
```

Reference: [FEED's white Type R car](https://www.instagram.com/p/DK8I0IuSoIG/)

`scripts/build-nopro-nb.py` models a NoPro inspired front bumper, side steps and rear bumper for
the NB. The front and rear keep the stock bumper down to a level cut under the lamps, so those
seams are the stock ones. The front is triangulated from two cars. The rear and side steps come
from the black car only and rest on its caption. The step depth, undersides and the inside of
the openings are estimated, and that owner's canards, lip end plates and ducktail are left out.

```powershell
blender -b --python-exit-code 1 --python scripts/build-nopro-nb.py -- public
```

References: [black NB](https://www.instagram.com/p/DIR415MzdkY/),
[second NB](https://www.instagram.com/p/DP6emUhkWkX/)

`scripts/build-tuckin99-nb.py` models the GT wing of Tuckin99's NB1: a painted blade and end
plates on two silver trussed stands. It is measured from one rear three-quarter photo, so the
blade's section and underside are estimated, and its maker is unknown. The rest of that car's
kit is the Charge Speed one, which `charge-speed` already covers.

```powershell
blender -b --python-exit-code 1 --python scripts/build-tuckin99-nb.py -- public
```

Reference: [Tuckin99's NB](https://www.instagram.com/p/C99gYu_i9J6/)

### KG Works for the NB2

`scripts/build-kg-works.py` models the KG Works front bumper, side skirts and rear bumper on the
NB2 body and writes them to `public/body/nb2/`. The front and rear keep the stock bumper down to
a level cut just under the lamps, so every seam is the stock one. Outlines were measured from the
maker's photos, with each camera fitted to the lamps and seams.

- Front: a rounded edge under the lamps, two meshed openings with a shelf below them, and a
  centre panel set off by a groove, with two round lamps.
- Rear: a plate recess over a slot, two cut-outs with twin tailpipes, and the maker's mesh garnish
  between the tail lights. The tail lights stay stock, as on the maker's car.
- Skirts: a meshed scoop at each end and a fold under the door.

No straight side view was usable, so how far the parts stand out is an estimate. The number plate
and the side markers are left off.

```powershell
blender -b --python-exit-code 1 --python scripts/build-kg-works.py -- public
```

References: [KG Works demo car and brochure](https://www.instagram.com/p/C-0TLRNx0FQ/)

### Mazda appearance kit for the NB (`mazdaspeed-nb2`)

`scripts/build-mazdaspeed-nb2.py` models the kit Mazda sold for the 2001-2005 car, which owners call
the "large tupperware" and replica makers sell as a Mazdaspeed kit. It is not the A-Spec kit, nor the
lip of the 2004-2005 Mazdaspeed Miata, which runs below the fog lights. The front fits the NB2 only.
The sills and rear spats fit both NBs and are written to `public/body/nb/`.

- Front: an air dam over the lower half of the stock NB2 bumper, with wings beside the mouth, a
  hollow around each stock fog light, a fold around the nose and a slot below it on each side.
- Sills: one piece from arch to arch, hollow at the ends and rounded under the door. Their upper
  edges follow this body's door, whose lower corners differ from the real one's.
- Rear: only the spats behind the wheels, on the stock bumper.

Outlines were read from one front, one side and one rear photo, with each camera fitted to the car,
to about an inch. How far the parts stand out, and their undersides, are estimates. The seam sits
slightly higher than in the photos, to clear this body's fog lights.

```powershell
blender -b --python-exit-code 1 --python scripts/build-mazdaspeed-nb2.py -- public
```

References: [replica kit on three cars](https://sps-motorsportshop.com/en/part-shop/performance-parts/mazda-mx-5-nbfl-2001-2005/exterior/bodykits/2604/sps-motorsport-bodykit-mazdaspeed-mx-5-nbfl),
[Mazda Motorsports' reissue of the front](https://www.mazdamotorsports.com/?p=18127)

### AutoExe NB-04 for the NB2

`scripts/build-autoexe-nb04.py` models AutoExe's NB-04 front nose on the NB2 body and writes it to
`public/body/nb2/bumper-front/`. AutoExe lists it for chassis numbers from 200001, the facelift car.
It keeps the stock bumper down to a level cut just under the lamps, so every seam is the stock one.

It has a stepped line round a wide grille frame, a mouth with a flat top and a smiling lower edge
over a dished shelf, and fog lamps set back in hollows over a blade with a sharp outer edge.
Outlines and depths were measured from the maker's two front three-quarter photos, one from each
side, with each camera fitted to the lamps, hood line, windshield and door handle.

How far the lip under the mouth stands out is an estimate, as no photo shows it from the side. The
number plate and the maker's lettering are left off. The rest of the maker's car has stock panels.

```powershell
blender -b --python-exit-code 1 --python scripts/build-autoexe-nb04.py -- public
```

References: [NB-04 launch article and photos](https://car.watch.impress.co.jp/docs/news/487153.html)

### CarbonMiata widebody for both NBs (`carbonmiata`)

`scripts/build-carbonmiata-flares.py` builds the bolted overfenders over the arches `cut-nb-arches.py` cuts.
The front one covers nearly the whole fender, from the lamp and the bumper's corner to the door gap and the
sill, with a crease that fades out behind the wheel; the rear one runs from the sill behind the door to a point
under the tail lamp. The wheel edges stand 36.9 inches from the car's middle at the front and 37.3 at the rear,
for the seller's 70 and 80 mm. The front foot dips deep under the bumper's corner, so any bumper meets it;
bumpers and skirts that are wider than stock cover the feet's lower ends.

```powershell
python3 scripts/build-carbonmiata-flares.py public
```

`scripts/build-carbonmiata-bumper.py` builds the front bumper, one file for both cars. It keeps the stock NB1
bumper down to the brow under the lamps and around the corners, where the NB2's is the same, and runs a new skin
between them: the meshed mouth, the crease above the round hole, the scoop below it and a short chin. It is no
longer than the stock nose.

```powershell
python3 scripts/build-carbonmiata-bumper.py public
```

References: [the seller's page](https://www.carbonmiata.com/shop/widebody-kit-overfenders-bumper-for-miata-nb-1576)

## ND body

`models/nd/nd-body-original.glb` is the untouched ND model: realistic, with an engine, a cabin and a soft
top. `scripts/restyle-nd-body.py` brings it down to the plain style of the NA and NB and writes
`public/nd_render.glb`, the fixed shell, and a stock part each for the bumpers, skirts, mirrors and roof:

```sh
blender -b --python-exit-code 1 --python scripts/restyle-nd-body.py -- public
```

- Everything that can't be seen from outside is left out, and so are the splitter, the blades under the
  skirts, the exhaust, the antenna and the brakes. The grille is one dark sheet.
- Body panels keep the original's shape. The markers beside the wheel arches and the fender vents are
  painted over, and the mirrors are painted whole.
- The roof is the RF's, drawn from scratch in `scripts/rf_roof.py` to photographs, so its proportions are
  by eye. One skin runs from the windshield to the deck, and the side windows, the rear window's notch and
  the seams are cut out of it. The tables at the top of the file hold its lines, in inches.

## ND kits

`scripts/build-nd-kits.py` draws the MS Aero, CS and GV inspired kits and writes them to `public/body/nd/`:

```sh
blender -b --python-exit-code 1 --python scripts/build-nd-kits.py -- public
```

Each part is a cross-section swept round the stock bumper, along the sill or across the boot lid, so its
shape is a few short tables of heights and reaches in inches. `scripts/nd_panels.py` holds the sweeping and
the export. The parts bolt over the stock panels in `public`, so run it again after `restyle-nd-body.py`.
They are drawn by eye from shop photos, since none of the makers publishes sizes, and have no exhaust
cut-outs. Then render their pictures (see "Pictures in the part picker").

## Racing Beat RB-02, Mazdaspeed MS-01, Hayashi Street and phone dial wheels

`scripts/build-classic-wheels.py` models four period wheels. Proportions are read from
photos, not measured, and none carry logos. The RB-02 is three-piece, with its bolts and
dummy centre-lock nut as hardware; its lugs are hidden under the cover, as on the MS-01.
The Hayashi is the eight-spoke Street, 4x100 with open lugs. The phone dial is the
three-piece version, with five collared holes, five lugs and forty rim bolts, not
Porsche's one-piece original. The script writes `RB02.glb`, `MS01.glb`, `Hayashi.glb` and
`PhoneDial.glb` to `models/wheels/` and `public/`; run
`scripts/render-wheel-thumbnails.py -- RB02 MS01 Hayashi PhoneDial` afterwards.

References: [RB-02](https://www.instagram.com/p/DB6xYxdylZq/),
[MS-01 chart](https://www.instagram.com/p/C82IEPnKakF/),
[Hayashi Street on a Eunos](https://www.instagram.com/p/DLnKNtBJNYv/),
[phone dials on an NB](https://www.instagram.com/p/DLFf9sZRkAW/),
[the same design from Autostrada](https://www.vwvortex.com/threads/project-not-touch-tone.4959601/)

## Wheel cleanup

The wheels in `public/` are `scripts/split-wheel-parts.py` output with two later passes:
`scripts/round-wheel-rims.py` rebuilds the 24 and 30-sided lips and barrels as round ones,
and `scripts/clean-wheel-faces.py` repairs faces, centre caps and over-long hardware.
Each writes only its own parts, which were then joined into one file per wheel.
Running the splitter again overwrites that work, so both passes have to follow it.
The originals in `models/wheels/` are unchanged.

## Trunk lid repair

`scripts/remove-na-trunk-remnant.py` removes a leftover spoiler underside from the NA shell.
It rose through the trunk lid as a ragged line on the stock car and under every wing. It
writes the repaired scene, manifest and `na_render.glb`, and stops if the piece is already
gone. Run it before the kit scripts when starting from an older scene:

```powershell
blender -b --python-exit-code 1 --python scripts/remove-na-trunk-remnant.py -- build/trunk
```

## Stock nose lamps

The scene's stock running lamps had been moved for the BN bumper, which sank the lamps of every
kit that copies the stock nose. `scripts/repair-na-stock-nose.py` puts them back where
`stock.glb` has them and lowers a stray point beside the hood. Run it before the kit scripts
when starting from an older scene, then rebuild the kit fronts:

```powershell
blender -b --python-exit-code 1 --python scripts/repair-na-stock-nose.py -- build/nose
```
