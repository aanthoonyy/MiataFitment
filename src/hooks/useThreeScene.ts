import * as THREE from "three";
import { useCallback, useEffect, useRef } from "react";

import { createSceneFitment } from "@/assets/sceneFitment";
import { aimAtCentre, makeCamera } from "@/assets/cameraMaker";
import { render } from "@/assets/renderer";
import { setUpLighting } from "@/assets/lighting";
import { createBubbles } from "@/assets/bubbles";
import { createCameraFlight } from "@/assets/cameraFlight";
import { leashPivot } from "@/assets/pivotLeash";
import { PART_SHOTS } from "@/constants/partShots";
import { centreInUncoveredArea } from "@/assets/viewOffset";
import { useFitmentStore, useUIStore } from "@/stores";
import type { BounceState } from "@/types/bounce";
import { createBounceState, isBounceSettled, stepBounce } from "@/utils/bounceSimulation";
import type { SceneFitment } from "@/types/scene";
import type { FocusTarget } from "@/types/partShots";

// Transparent so the CSS sky behind the canvas shows through.
const SCENE_BACKGROUND_COLOR = "#ffffff";
const SCENE_CONTAINER_ID = "three-container";
const SETTINGS_PANEL_ID = "settings-panel";
// Pause on the finished part before gliding back, and room to open the next dropdown.
const RETURN_DELAY_MS = 1500;

export const useThreeScene = () => {
  const fitmentRef = useRef<SceneFitment | null>(null);
  const bounceStateRef = useRef<BounceState | null>(null);
  const bounceClockRef = useRef(0);

  const model = useFitmentStore((s) => s.model);
  const settings = useFitmentStore((s) => s.settings);
  const wheelDesign = useFitmentStore((s) => s.wheelDesign);
  const appearance = useFitmentStore((s) => s.appearance);
  const arms = useFitmentStore((s) => s.arms);
  const bounceRequested = useUIStore((s) => s.bounceRequested);

  const replaceFitment = useCallback(() => {
    const fitment = fitmentRef.current;
    if (!fitment) return;
    const { model, settings, wheelDesign, appearance, arms } = useFitmentStore.getState();
    fitment.replaceFitment({ model, settings, wheelDesign, appearance, arms });
  }, []);

  const stepBounceFrame = useCallback(() => {
    const state = bounceStateRef.current;
    if (!state) return;

    const now = performance.now() / 1000;
    const elapsedSeconds = now - bounceClockRef.current;
    bounceClockRef.current = now;

    const { springRateLbIn } = useFitmentStore.getState().settings;
    const stepped = stepBounce(state, elapsedSeconds, { springRateLbIn });
    bounceStateRef.current = stepped;
    fitmentRef.current?.showBounce(stepped.displacement);
    if (isBounceSettled(stepped)) {
      bounceStateRef.current = null;
      fitmentRef.current?.showBounce(null);
    }
  }, []);

  useEffect(() => {
    if (!bounceRequested) return;
    bounceStateRef.current = createBounceState(bounceStateRef.current);
    bounceClockRef.current = performance.now() / 1000;
    useUIStore.getState().clearBounceRequest();
  }, [bounceRequested]);

  // Setup makes the first fitment; subsequent store changes use this effect.
  useEffect(() => {
    replaceFitment();
  }, [model, wheelDesign, settings, appearance, arms, replaceFitment]);

  useEffect(() => {
    const scene = new THREE.Scene();
    const renderer = render();
    renderer.setClearColor(SCENE_BACKGROUND_COLOR, 0);

    const { camera, controls, startDistance } = makeCamera(renderer);
    const disposeLighting = setUpLighting(scene, renderer);
    const bubbles = createBubbles(scene);
    const drawingBuffer = new THREE.Vector2();
    const sizeBubbles = () => bubbles.resize(renderer.getDrawingBufferSize(drawingBuffer).y, camera);
    sizeBubbles();
    bubbles.setVisible(useUIStore.getState().showBubbles);
    const unsubscribeBubbles = useUIStore.subscribe((state, previous) => {
      if (state.showBubbles !== previous.showBubbles) bubbles.setVisible(state.showBubbles);
    });
    fitmentRef.current = createSceneFitment(
      scene,
      ({ kind, cause }) => {
        console.error(`Failed to load ${kind} model`, cause);
      },
      (status) => useUIStore.getState().setBodyLoadStatus(status),
      (rake) => useUIStore.getState().setRake(rake),
    );
    fitmentRef.current.showGround(useUIStore.getState().showGround);
    const unsubscribeGround = useUIStore.subscribe((state, previous) => {
      if (state.showGround !== previous.showGround) fitmentRef.current?.showGround(state.showGround);
    });
    const unsubscribeRetry = useUIStore.subscribe((state, previous) => {
      if (state.bodyRetryRequest !== previous.bodyRetryRequest) replaceFitment();
    });
    // Bounds the pan leash keeps the pivot inside; refreshed whenever bodywork lands.
    const carBounds = new THREE.Box3();
    const unsubscribeBounds = useUIStore.subscribe((state, previous) => {
      if (state.bodyLoadStatus.phase === "ready" && previous.bodyLoadStatus.phase !== "ready")
        carBounds.setFromObject(scene);
    });

    // Centre on the car once it first appears; later loads leave the user's view alone.
    const unsubscribeAim = useUIStore.subscribe((state, previous) => {
      if (state.bodyLoadStatus.phase !== "ready" || previous.bodyLoadStatus.phase === "ready") return;
      aimAtCentre(camera, controls, scene);
      unsubscribeAim();
    });

    const flight = createCameraFlight(camera, controls);
    // Real centres for parts the scene can locate exactly; the rest use the shot's estimate.
    const partAnchor = (part: FocusTarget) =>
      part === "wheels" ? (fitmentRef.current?.frontWheelCentre() ?? null) : null;
    let returnTimer = 0;
    const unsubscribeFocus = useUIStore.subscribe((state, previous) => {
      const part = state.focusedPart ?? previous.focusedPart;
      const editingTab = part === "wheels" ? "wheels" : "car";
      const leftCustomisation = !state.isSettingsOpen || state.activeTab !== editingTab;
      // Clearing re-enters this listener, which glides back straight away.
      if (leftCustomisation && state.focusedPart) {
        state.setFocusedPart(null);
        return;
      }
      if (state.focusedPart === previous.focusedPart) return;

      window.clearTimeout(returnTimer);
      if (state.focusedPart) flight.focus(PART_SHOTS[state.focusedPart], scene, partAnchor(state.focusedPart));
      else returnTimer = window.setTimeout(() => flight.release(), leftCustomisation ? 0 : RETURN_DELAY_MS);
    });
    replaceFitment();

    let frameId = 0;
    let lastFrameAt = performance.now();
    const renderFrame = () => {
      frameId = requestAnimationFrame(renderFrame);
      const now = performance.now();
      const elapsedSeconds = (now - lastFrameAt) / 1000;
      lastFrameAt = now;
      controls.update();
      stepBounceFrame();
      bubbles.step(elapsedSeconds);
      flight.step();
      if (!flight.isFlying()) leashPivot(controls, carBounds, startDistance, elapsedSeconds);
      centreInUncoveredArea(camera, document.getElementById(SETTINGS_PANEL_ID));
      renderer.render(scene, camera);
    };
    renderFrame();

    document.getElementById(SCENE_CONTAINER_ID)?.appendChild(renderer.domElement);

    // Keep the canvas and camera matched to the window (phone rotation, browser resize).
    const onResize = () => {
      renderer.setSize(window.innerWidth, window.innerHeight);
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      sizeBubbles();
    };
    window.addEventListener("resize", onResize);

    return () => {
      window.removeEventListener("resize", onResize);
      unsubscribeRetry();
      unsubscribeGround();
      unsubscribeBubbles();
      unsubscribeAim();
      unsubscribeBounds();
      unsubscribeFocus();
      window.clearTimeout(returnTimer);
      flight.dispose();
      cancelAnimationFrame(frameId);
      controls.dispose();
      fitmentRef.current?.dispose();
      fitmentRef.current = null;
      useUIStore.getState().setBodyLoadStatus({ phase: "idle", hasBody: false });
      bounceStateRef.current = null;
      bubbles.dispose();
      disposeLighting();
      renderer.dispose();
      renderer.domElement.remove();
    };
  }, [replaceFitment, stepBounceFrame]);
};
