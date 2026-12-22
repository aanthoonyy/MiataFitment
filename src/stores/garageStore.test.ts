import { beforeEach, describe, expect, it, vi } from "vitest";

import { createGarageConfig, deleteGarageConfig, listGarageConfigs } from "@/services/garageAPI";
import { listLocalConfigs } from "@/services/localGarage";
import type { SavedConfig } from "@/types/garage";
import { useGarageStore } from "./garageStore";
import { useUIStore } from "./uiStore";

vi.mock("@/services/garageAPI", () => ({
  createGarageConfig: vi.fn(),
  deleteGarageConfig: vi.fn(),
  listGarageConfigs: vi.fn(),
  updateGarageConfig: vi.fn(),
}));
vi.mock("@/services/localGarage", () => ({
  createLocalConfig: vi.fn(),
  deleteLocalConfig: vi.fn(),
  listLocalConfigs: vi.fn(),
  updateLocalConfig: vi.fn(),
}));

const build = (name: string): SavedConfig => ({ id: name, name, updatedAt: "2026-01-01" });
const names = () => useGarageStore.getState().configs.map((config) => config.name);

function pending<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

beforeEach(() => {
  vi.resetAllMocks();
  vi.spyOn(console, "error").mockImplementation(() => undefined);
  useGarageStore.setState(useGarageStore.getInitialState(), true);
  useUIStore.setState(useUIStore.getInitialState(), true);
});

describe("garage", () => {
  it("drops an account's builds that arrive after logging out", async () => {
    const account = pending<SavedConfig[]>();
    vi.mocked(listGarageConfigs).mockReturnValue(account.promise);
    vi.mocked(listLocalConfigs).mockResolvedValue([build("guest")]);

    const accountLoad = useGarageStore.getState().fetchConfigs("user");
    await useGarageStore.getState().fetchConfigs(null);
    account.resolve([build("account")]);
    await accountLoad;

    expect(names()).toEqual(["guest"]);
    expect(useGarageStore.getState().loading).toBe(false);
  });

  it("does not pass guest builds off as the account's when loading fails", async () => {
    vi.mocked(listLocalConfigs).mockResolvedValue([build("guest")]);
    vi.mocked(listGarageConfigs).mockRejectedValue(new Error("offline"));

    await useGarageStore.getState().fetchConfigs(null);
    await useGarageStore.getState().fetchConfigs("user");

    expect(names()).toEqual([]);
    expect(useUIStore.getState().notice).not.toBeNull();
  });

  it("keeps what is showing when refreshing the same garage fails", async () => {
    vi.mocked(listGarageConfigs)
      .mockResolvedValueOnce([build("mine")])
      .mockRejectedValueOnce(new Error("offline"));

    await useGarageStore.getState().fetchConfigs("user");
    await useGarageStore.getState().fetchConfigs("user");

    expect(names()).toEqual(["mine"]);
  });

  it("saves once when asked twice in a row", async () => {
    const saved = pending<SavedConfig>();
    vi.mocked(createGarageConfig).mockReturnValue(saved.promise);
    useGarageStore.setState({ userId: "user", saveName: "Track" });

    const { saveConfig } = useGarageStore.getState();
    const saves = Promise.all([saveConfig("user", "Track", {}), saveConfig("user", "Track", {})]);
    saved.resolve(build("Track"));
    await saves;

    expect(createGarageConfig).toHaveBeenCalledTimes(1);
    expect(names()).toEqual(["Track"]);
  });

  it("does not add a finished save to someone else's garage", async () => {
    const saved = pending<SavedConfig>();
    vi.mocked(createGarageConfig).mockReturnValue(saved.promise);
    vi.mocked(listLocalConfigs).mockResolvedValue([]);
    useGarageStore.setState({ userId: "user", saveName: "Track" });

    const save = useGarageStore.getState().saveConfig("user", "Track", {});
    await useGarageStore.getState().fetchConfigs(null);
    saved.resolve(build("Track"));
    await save;

    expect(names()).toEqual([]);
  });

  it("keeps the build and says so when a delete fails", async () => {
    vi.mocked(deleteGarageConfig).mockRejectedValue(new Error("offline"));
    useGarageStore.setState({ userId: "user", configs: [build("mine")] });

    await useGarageStore.getState().deleteConfig("mine");

    expect(names()).toEqual(["mine"]);
    expect(useUIStore.getState().notice).not.toBeNull();
  });
});
