import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Settings } from "@/types/settings";
import {
    isLeft as isLeftCorner,
    type CarModel,
    type WheelPosition,
} from "@/constants/wheelPositions";
import type { WheelDesign } from "@/constants/wheelDesigns";
import { isThreePiece, wheelModelPath } from "@/constants/wheelDesigns";
import { calculateWheelPosition } from "./common/wheelPositionCalculator";
import { axleSettings } from "./common/axleSettings";
import { inchesToFeet, mmToFeet } from "@/utils/unitConversions";
import type { ShellEdges, WheelFace, WheelModel, WheelPart } from "@/types/wheels";
import { borrowGeometry, borrowMaterial, disposeObject } from "./common/disposeObject";
import { wheelPartMaterial } from "./common/wheelMaterials";
import { RIM_FLANGE_HEIGHT_IN, RIM_FLANGE_WIDTH_IN } from "@/constants/rimFlange";
import { SHELL_MESH_NAMES, WHEEL_PART_MESH_NAMES } from "@/constants/wheelFinish";

// --- knobs for fitting a .glb design to a wheel size -----------------------
// Fractions are of the wheel's radius unless named otherwise.

// How close to the axle a vertex has to be to count as part of the hub. Loose
// enough to catch the bore lip, tight enough to exclude the spokes.
const HUB_RADIUS_THRESHOLD = 0.15;

// The mounting pad is wider than the bore, so it needs a wider net.
const MOUNTING_PAD_RADIUS_THRESHOLD = 0.25;

// How far out, as a fraction of the face's own radius, the face counts as its
// rim, which is where it joins the lip and barrel.
const FACE_RIM_FRACTION = 0.93;

// A face reaching this far out runs into the flange itself, so there is no lip
// for it to slide along and offset can't change its dish.
const FULL_FACE_RADIUS = 0.95;

// High offsets push the face outboard. It stops with its front this far inside
// the flange, and with this much lip showing, unless it was drawn with less.
const MIN_FACE_RECESS_IN = 0.1;
const MIN_LIP_DEPTH_IN = 0.75;

// Lip edges are a fixed shape on a real wheel, so this much at each end of the
// shell keeps its shape while the rest changes length.
const RIGID_EDGE_DEPTH_IN = 0.5;

// The tire seats against a raised flange at each end of the wheel. Designs draw
// the outboard one thinner than that and mostly leave the inboard one out, so the
// fitter adds its own, overlapping the tire so no gap opens between them.
const FLANGE_SEGMENTS = 72;
const BEAD_OVERLAP_IN = 0.04;
const FLANGE_DEPTH_IN = RIM_FLANGE_WIDTH_IN + BEAD_OVERLAP_IN;
const FLANGE_WALL_HEIGHT_IN = 0.2;
// Just outside the drawn lip, so the two surfaces don't flicker through each other.
const FLANGE_CLEARANCE_IN = 0.02;

// Where to look for the drawn lip's edge: shell this close to full radius, within
// this far of the outboard end.
const EDGE_RADIUS = 0.985;
const EDGE_SEARCH_DEPTH = 0.13;
// How near the inboard end a vertex has to be to belong to the barrel's last ring.
const END_RING_DEPTH = 0.005;

// The stand-in wheel drawn when no .glb design is selected: a thin disc at the
// mounting face with a barrel either side of it. Sizing and placement are read
// off these meshes even when a design hides them, so they exist at every size.
const PLATE_RADIUS_IN = 7;
const PLATE_THICKNESS_IN = 0.01;
const CYLINDER_SEGMENTS = 32;

// -------------------------------------------------------------------------

// One fetch, parse and normalise per design, shared by all four corners, and
// only for designs actually selected.
const wheelModelPromises = new Map<string, Promise<WheelModel>>();

// Bakes the .glb into a canonical shape the fitter can work in: Y is the axle
// with +Y outboard and 0 at the outboard flange, everything is in units of the
// wheel's radius, and the radial axes are centred on the axle. Doing this once
// means re-exporting the model at a different orientation or scale costs
// nothing.
function normalizeWheelModel(scene: THREE.Object3D, path: string, threePiece: boolean): WheelModel {
    scene.updateWorldMatrix(true, true);

    const parts: WheelPart[] = [];
    scene.traverse((child) => {
        const mesh = child as THREE.Mesh;
        if (!mesh.isMesh) return;
        const geometry = mesh.geometry.clone();
        geometry.applyMatrix4(mesh.matrixWorld);
        // The authored material is dropped for the part's shared one, which the
        // finish settings recolour. One-piece designs are face all over, since
        // their lip and hardware are the same casting.
        const role = threePiece ? WHEEL_PART_MESH_NAMES[mesh.name] ?? "face" : "face";
        parts.push({ geometry, material: wheelPartMaterial(role), isShell: SHELL_MESH_NAMES.has(mesh.name) });
    });

    const box = new THREE.Box3();
    for (const part of parts) {
        part.geometry.computeBoundingBox();
        box.union(part.geometry.boundingBox!);
    }
    const size = box.getSize(new THREE.Vector3());
    const center = box.getCenter(new THREE.Vector3());

    // A wheel is always narrower than it is round, so the shortest side of the
    // bounding box is the axle.
    const toAxleY = new THREE.Matrix4();
    let axleLength: number;
    let radialLength: number;
    if (size.x <= size.y && size.x <= size.z) {
        toAxleY.makeRotationZ(Math.PI / 2);
        axleLength = size.x;
        radialLength = Math.max(size.y, size.z);
    } else if (size.y <= size.z) {
        axleLength = size.y;
        radialLength = Math.max(size.x, size.z);
    } else {
        toAxleY.makeRotationX(-Math.PI / 2);
        axleLength = size.z;
        radialLength = Math.max(size.x, size.y);
    }
    const normalize = new THREE.Matrix4()
        .multiply(new THREE.Matrix4().makeTranslation(0, -axleLength / radialLength, 0))
        .multiply(
            new THREE.Matrix4().makeScale(
                2 / radialLength,
                2 / radialLength,
                2 / radialLength,
            ),
        )
        .multiply(toAxleY)
        .multiply(
            new THREE.Matrix4().makeTranslation(-center.x, -center.y, -center.z),
        );

    for (const part of parts) part.geometry.applyMatrix4(normalize);

    // Everything past here is measured off the model so a new design needs no
    // hand-entered numbers.
    const width = (2 * axleLength) / radialLength;

    // A wheel's hub always sits nearer the face than the back, so the end it
    // leans towards is the outboard one. Median rather than mean, so a stray
    // vertex or a lug boss can't drag it.
    const hub: number[] = [];
    forEachVertex(parts, (radius, y) => {
        if (radius < HUB_RADIUS_THRESHOLD) hub.push(y);
    });
    if (!hub.length) {
        console.warn("Wheel model has no material near its axle, so it may face inboard", path);
    }
    hub.sort((a, b) => a - b);
    if (hub.length && hub[hub.length >> 1] <= -width / 2) {
        const flip = new THREE.Matrix4()
            .multiply(new THREE.Matrix4().makeTranslation(0, -width, 0))
            .multiply(new THREE.Matrix4().makeRotationX(Math.PI));
        for (const part of parts) part.geometry.applyMatrix4(flip);
    }

    for (const { geometry, isShell } of parts) {
        if (isShell) continue;
        geometry.computeVertexNormals();
        geometry.computeBoundingBox();
        borrowGeometry(geometry);
    }

    return { parts, width, face: measureFace(parts), edges: measureShellEdges(parts, width) };
}

function forEachVertex(parts: WheelPart[], visit: (radius: number, y: number) => void) {
    for (const { geometry } of parts) {
        const position = geometry.attributes.position as THREE.BufferAttribute;
        for (let i = 0; i < position.count; i++) {
            visit(Math.hypot(position.getX(i), position.getZ(i)), position.getY(i));
        }
    }
}

function measureShellEdges(parts: WheelPart[], width: number): ShellEdges {
    let outboardDepth = EDGE_SEARCH_DEPTH;
    let inboardRadius = 0;
    forEachVertex(parts.filter((part) => part.isShell), (radius, y) => {
        if (radius >= EDGE_RADIUS) outboardDepth = Math.min(outboardDepth, -y);
        if (width + y < END_RING_DEPTH) inboardRadius = Math.max(inboardRadius, radius);
    });
    return { outboardDepth, inboardRadius };
}

function measureFace(parts: WheelPart[]): WheelFace {
    const faceParts = parts.filter((part) => !part.isShell);

    let outerRadius = 0;
    let front = Infinity;
    let back = 0;
    let pad = 0;
    forEachVertex(faceParts, (radius, y) => {
        outerRadius = Math.max(outerRadius, radius);
        front = Math.min(front, -y);
        back = Math.max(back, -y);
        if (radius < MOUNTING_PAD_RADIUS_THRESHOLD) pad = Math.max(pad, -y);
    });

    let rimFront = Infinity;
    let rimBack = 0;
    forEachVertex(faceParts, (radius, y) => {
        if (radius < outerRadius * FACE_RIM_FRACTION) return;
        rimFront = Math.min(rimFront, -y);
        rimBack = Math.max(rimBack, -y);
    });

    return { outerRadius, front, pad: pad || back, rimFront, rimBack };
}

function loadWheelModel(design: WheelDesign, path: string): Promise<WheelModel> {
    let promise = wheelModelPromises.get(design);
    if (!promise) {
        promise = new Promise((resolve, reject) => {
            new GLTFLoader().load(
                path,
                (gltf) => {
                    try {
                        resolve(normalizeWheelModel(gltf.scene, path, isThreePiece(design)));
                    } catch (error) {
                        reject(error);
                    } finally {
                        disposeObject(gltf.scene);
                    }
                },
                undefined,
                (error) => reject(error),
            );
        });
        wheelModelPromises.set(design, promise);
        void promise.catch(() => {
            if (wheelModelPromises.get(design) === promise) {
                wheelModelPromises.delete(design);
            }
        });
    }
    return promise;
}

// How far to slide the face inboard from where it was drawn, in feet, so that
// its mounting pad lands where the offset puts the hub.
function faceShiftFt(face: WheelFace, radiusFt: number, halfWidthFt: number, offsetFt: number): number {
    if (face.outerRadius >= FULL_FACE_RADIUS) return 0;

    const front = face.front * radiusFt;
    const rimFront = face.rimFront * radiusFt;
    const wanted = halfWidthFt - offsetFt - face.pad * radiusFt;
    const shallowest = Math.max(
        Math.min(0, inchesToFeet(MIN_FACE_RECESS_IN) - front),
        Math.min(0, inchesToFeet(MIN_LIP_DEPTH_IN) - rimFront),
    );
    const deepest = 2 * halfWidthFt - 2 * inchesToFeet(RIGID_EDGE_DEPTH_IN) - face.rimBack * radiusFt;
    return Math.max(shallowest, Math.min(wanted, deepest));
}

// Depths in from the outboard flange, as drawn and as fitted. The shell is
// stretched between these pairs: rigid at each end and where the face joins it,
// so only plain lip and barrel change length.
function shellKnots({ width, face }: WheelModel, radiusFt: number, widthFt: number, shiftFt: number) {
    const drawnWidthFt = width * radiusFt;
    const edgeFt = inchesToFeet(RIGID_EDGE_DEPTH_IN);
    const inboardEdge: [number, number] = [drawnWidthFt - edgeFt, widthFt - edgeFt];

    const knots: [number, number][] = [[0, 0]];
    // A face drawn over the lip's edge leaves no lip between them, so a knot is only
    // kept while both depths still climb; otherwise the shell would fold back.
    const addKnot = (drawn: number, fitted: number) => {
        const [lastDrawn, lastFitted] = knots[knots.length - 1];
        const climbs = drawn > lastDrawn && fitted > lastFitted;
        if (climbs && drawn < inboardEdge[0] && fitted < inboardEdge[1]) knots.push([drawn, fitted]);
    };
    if (face.rimFront * radiusFt > edgeFt) addKnot(edgeFt, edgeFt);
    addKnot(face.rimFront * radiusFt, face.rimFront * radiusFt + shiftFt);
    addKnot(face.rimBack * radiusFt, face.rimBack * radiusFt + shiftFt);
    knots.push(inboardEdge, [drawnWidthFt, widthFt]);
    return knots;
}

// The flange at each end, as a turned ring: out to full radius, along to the
// tire's bead, then a short wall down behind the rubber.
function flangeRings({ edges }: WheelModel, radiusFt: number, halfWidthFt: number): THREE.BufferGeometry[] {
    const outerFt = radiusFt + inchesToFeet(FLANGE_CLEARANCE_IN);
    const wallFootFt = radiusFt - inchesToFeet(FLANGE_WALL_HEIGHT_IN);
    const seatFt = halfWidthFt - inchesToFeet(FLANGE_DEPTH_IN);
    const lipEdgeFt = halfWidthFt - edges.outboardDepth * radiusFt;

    const ring = (points: [number, number][]) =>
        new THREE.LatheGeometry(points.map(([radius, y]) => new THREE.Vector2(radius, y)), FLANGE_SEGMENTS);
    return [
        ring([[outerFt, Math.max(lipEdgeFt, seatFt)], [outerFt, seatFt], [wallFootFt, seatFt]]),
        ring([[edges.inboardRadius * radiusFt, -halfWidthFt], [outerFt, -halfWidthFt], [outerFt, -seatFt], [wallFootFt, -seatFt]]),
    ];
}

function alongKnots(knots: [number, number][], depth: number): number {
    let i = 1;
    while (i < knots.length - 1 && depth > knots[i][0]) i++;
    const [fromStart, toStart] = knots[i - 1];
    const [fromEnd, toEnd] = knots[i];
    if (fromEnd === fromStart) return toEnd;
    return toStart + ((depth - fromStart) / (fromEnd - fromStart)) * (toEnd - toStart);
}

// The face only ever changes size and depth, so every corner and every size shares
// one geometry and the mesh does the scaling.
function placeFace(part: WheelPart, radiusFt: number, frontFt: number): THREE.Mesh {
    const face = new THREE.Mesh(part.geometry, part.material);
    face.scale.setScalar(radiusFt);
    face.position.y = frontFt;
    return face;
}

function stretchShell(part: WheelPart, knots: [number, number][], radiusFt: number, halfWidthFt: number): THREE.Mesh {
    const geometry = part.geometry.clone();
    const position = geometry.attributes.position as THREE.BufferAttribute;
    for (let i = 0; i < position.count; i++) {
        position.setXYZ(
            i,
            position.getX(i) * radiusFt,
            halfWidthFt - alongKnots(knots, -position.getY(i) * radiusFt),
            position.getZ(i) * radiusFt,
        );
    }
    // The stretch is uneven, so the baked normals no longer match the surface.
    // Hard edges survive because the export splits vertices there.
    geometry.computeVertexNormals();
    // The clone brought along the unfitted model's bounds.
    geometry.computeBoundingBox();
    return new THREE.Mesh(geometry, part.material);
}

// Scales the face and its hardware evenly, so spokes and bolts keep the shape
// they were drawn with, and takes up width and dish in the lip and barrel.
function fitWheelModel(
    wheelModel: WheelModel,
    wheelWidthIn: number,
    wheelDiameterIn: number,
    wheelOffsetMm: number,
) {
    // Same units as the placeholder wheel: scene units are feet, specs are inches.
    const halfWidthFt = inchesToFeet(wheelWidthIn / 2 + RIM_FLANGE_WIDTH_IN);
    const radiusFt = inchesToFeet(wheelDiameterIn / 2 + RIM_FLANGE_HEIGHT_IN);
    const shiftFt = faceShiftFt(wheelModel.face, radiusFt, halfWidthFt, mmToFeet(wheelOffsetMm));
    const knots = shellKnots(wheelModel, radiusFt, 2 * halfWidthFt, shiftFt);

    const group = new THREE.Group();
    for (const part of wheelModel.parts) {
        group.add(part.isShell
            ? stretchShell(part, knots, radiusFt, halfWidthFt)
            : placeFace(part, radiusFt, halfWidthFt - shiftFt));
    }

    const shell = wheelModel.parts.find((part) => part.isShell);
    if (shell) {
        for (const ring of flangeRings(wheelModel, radiusFt, halfWidthFt)) {
            group.add(new THREE.Mesh(ring, shell.material));
        }
    }
    return group;
}

export interface WheelBuild {
    wheel: THREE.Object3D;
    fitted?: Promise<THREE.Object3D>;
    hideFallback?: () => void;
}


// Shared by every placeholder wheel, made once, for the same reason as the tire
// material: rebuilding per settings change recompiled their shaders each time.
// `hiddenPlate` stands in once the real model arrives, since hiding the shared
// plate material itself would hide every placeholder at once.
let sharedPlaceholderMaterials: { plate: THREE.Material; hiddenPlate: THREE.Material; barrel: THREE.Material } | null = null;

function placeholderMaterials() {
    if (sharedPlaceholderMaterials) return sharedPlaceholderMaterials;
    const plate = new THREE.MeshBasicMaterial({color: 0xC0C0C0, transparent: true, opacity: 0.5});
    const barrel = new THREE.MeshPhysicalMaterial({color: 0xFFFFFF});
    barrel.roughness = 0.2;
    barrel.metalness = .5;
    barrel.specularIntensity = 1;
    barrel.clearcoat = 1;
    barrel.clearcoatRoughness = 0.1;
    const hiddenPlate = new THREE.MeshBasicMaterial({visible: false});
    borrowMaterial([plate, hiddenPlate, barrel]);
    sharedPlaceholderMaterials = { plate, hiddenPlate, barrel };
    return sharedPlaceholderMaterials;
}

export function makeWheels(
    wheelWidthIn: number,
    wheelDiameterIn: number,
    position: WheelPosition,
    settings: Settings,
    model: CarModel = "na",
    design: WheelDesign = "default"
): WheelBuild {
    const plateRadiusFt = inchesToFeet(PLATE_RADIUS_IN);
    const wheelGeometry = new THREE.CylinderGeometry(
        plateRadiusFt,
        plateRadiusFt,
        inchesToFeet(PLATE_THICKNESS_IN),
        CYLINDER_SEGMENTS,
    );
    const { plate, hiddenPlate, barrel } = placeholderMaterials();
    const wheel = new THREE.Mesh(wheelGeometry, plate);

    const barrelRadiusFt = inchesToFeet(wheelDiameterIn / 2 + RIM_FLANGE_HEIGHT_IN);
    const barrelWidthFt = inchesToFeet(wheelWidthIn / 2 + RIM_FLANGE_WIDTH_IN);
    const sideCylinderGeometry = new THREE.CylinderGeometry(
        barrelRadiusFt,
        barrelRadiusFt,
        barrelWidthFt,
        CYLINDER_SEGMENTS,
    );
    // Two half-width barrels, each sitting a quarter of the width either side of
    // the plate, so together they span the full wheel.
    const barrelOffsetFt = barrelWidthFt / 2;

    const sideCylinder1 = new THREE.Mesh(sideCylinderGeometry, barrel);
    sideCylinder1.position.y = barrelOffsetFt;
    wheel.add(sideCylinder1);

    const sideCylinder2 = new THREE.Mesh(sideCylinderGeometry, barrel);
    sideCylinder2.position.y = -barrelOffsetFt;
    wheel.add(sideCylinder2);

    const wheelData = calculateWheelPosition(position, settings, model);

    wheel.rotation.x = wheelData.rotation.x;
    wheel.rotation.z = wheelData.rotation.z;
    wheel.position.x = wheelData.position.x;
    wheel.position.y = wheelData.position.y;
    wheel.position.z = wheelData.position.z;

    const modelPath = wheelModelPath(design);
    if (modelPath) {
        const isLeft = isLeftCorner(position);
        const { wheelOffsetMm } = axleSettings(position, settings);

        // The model arrives after this returns; the caller has already placed
        // the wheel by then, so it just pops in a frame later.
        const fitted = loadWheelModel(design, modelPath)
            .then((wheelModel) => {
                const model = fitWheelModel(
                    wheelModel,
                    wheelWidthIn,
                    wheelDiameterIn,
                    wheelOffsetMm,
                );
                // Both sides get the same rotation onto the axle, so local +Y
                // points outboard on the left of the car and inboard on the
                // right. Spin the right side round to keep the face outside.
                if (!isLeft) model.rotation.x = Math.PI;
                return model;
            });
        // The scene fitment owner decides whether this result is still current.
        return {
            wheel,
            fitted,
            hideFallback: () => {
                wheel.material = hiddenPlate;
                sideCylinder1.visible = false;
                sideCylinder2.visible = false;
            },
        };
    }

    return { wheel };
}
