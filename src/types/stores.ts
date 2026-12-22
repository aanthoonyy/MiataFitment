import type { BodyLoadStatus } from "./bodyLoad";
import type { CarAppearance } from "@/utils/carAppearance";
import type { BodyParts, BodySlot } from "@/constants/bodyParts";
import type { FocusTarget } from "@/constants/partShots";
import type { Settings } from "./settings";
import type { Rake } from "./rake";
import type { SavedConfig, SavedConfigPayload } from "./garage";
import type { CarModel } from "@/constants/wheelPositions";
import type { WheelDesign } from "@/constants/wheelDesigns";
import type { WheelPartFinish, WheelPartRole } from "@/constants/wheelFinish";

// The complete model, fitment settings, and body appearance saved and shared.
export interface FitmentConfig {
    model: CarModel;
    settings: Settings;
    appearance: CarAppearance;
    // Missing from links and saves made before designs were included; loading
    // one of those leaves the wheels as they are.
    wheelDesign?: WheelDesign;
}

export interface FitmentStore {
    // State
    model: CarModel;
    settings: Settings;
    appearance: CarAppearance;
    // Purely how the wheel is drawn, so it stays out of Settings.
    wheelDesign: WheelDesign;

    // Whether the rear axle tracks the front. Lives here rather than with the
    // UI state because it decides what the settings themselves are, and the
    // store keeps the pair in step on every write.
    matchWheels: boolean;
    matchTires: boolean;

    setBodyPart: (slot: BodySlot, value: string) => void;
    setCarColor: (hex: string) => void;
    setCarMetallic: (metallic: boolean) => void;
    setWheelPartFinish: (part: WheelPartRole, patch: Partial<WheelPartFinish>) => void;

    // Body parts left on each generation, so switching away and back keeps a kit
    // that the other cars can't wear.
    partsByModel: Partial<Record<CarModel, BodyParts>>;

    // Actions
    setModel: (model: CarModel) => void;
    setWheelDesign: (design: WheelDesign) => void;
    updateSettings: (patch: Partial<Settings>) => void;
    resetSettings: () => void;
    loadConfig: (config: FitmentConfig) => void;
    setMatchWheels: (match: boolean) => void;
    setMatchTires: (match: boolean) => void;
}

export interface GarageStore {
    // State
    configs: SavedConfig[];
    saveName: string;
    saveDialogOpen: boolean;
    loading: boolean;
    saving: boolean;
    maxSaves: number;
    userId: string | null;

    // Actions
    setSaveName: (name: string) => void;
    setSaveDialogOpen: (open: boolean) => void;
    setMaxSaves: (max: number) => void;

    fetchConfigs: (userId: string | null) => Promise<void>;
    saveConfig: (
        userId: string | null,
        name: string,
        payload: SavedConfigPayload,
    ) => Promise<void>;
    overwriteConfig: (
        configId: string,
        payload: SavedConfigPayload,
    ) => Promise<void>;
    deleteConfig: (configId: string) => Promise<void>;
    resetSaveDialog: () => void;
}

// Lives here rather than with UIStore's other members because UIStore refers to
// it, and a type this small is not worth an import cycle.
export type SettingsTab = "alignment" | "wheels" | "tires" | "car" | "garage" | "settings";

/** A passing message; `undo` puts back whatever it is reporting. */
export interface UINotice {
    message: string;
    undo?: () => void;
}

export interface UIStore {
    notice: UINotice | null;
    setNotice: (notice: UINotice | null) => void;
    bodyLoadStatus: BodyLoadStatus;
    bodyRetryRequest: number;
    setBodyLoadStatus: (status: BodyLoadStatus) => void;
    retryBody: () => void;
    // Settings panel state
    isSettingsOpen: boolean;
    isSupportOpen: boolean;
    // Part the customisation card is editing, for the camera to close in on.
    focusedPart: FocusTarget | null;
    activeTab: SettingsTab;

    // Bounce simulation
    bounceRequested: boolean;
    showRake: boolean;
    showGround: boolean;
    showBubbles: boolean;
    // Measured off the ground grid each time the corners move; null until they first do.
    rake: Rake | null;

    // Actions
    setSettingsOpen: (open: boolean) => void;
    toggleSettings: () => void;
    setSupportOpen: (open: boolean) => void;
    setFocusedPart: (part: FocusTarget | null) => void;
    setActiveTab: (tab: SettingsTab) => void;
    requestBounce: () => void;
    clearBounceRequest: () => void;
    setShowRake: (show: boolean) => void;
    setShowGround: (show: boolean) => void;
    setShowBubbles: (show: boolean) => void;
    setRake: (rake: Rake) => void;
}

export interface UserSettingsStore {
    // State
    metric: boolean;
    loading: boolean;
    saving: boolean;
    error: unknown;

    // Actions
    setMetric: (metric: boolean, userId?: string | null) => Promise<void>;
    toggleMetric: (userId?: string | null) => Promise<void>;
    fetchSettings: (userId: string) => Promise<void>;
}
