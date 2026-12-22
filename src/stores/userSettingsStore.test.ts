import { beforeEach, expect, it, vi } from "vitest";

import { getUserSettings, saveUserSettings } from "@/services/userSettingsAPI";
import { useUserSettingsStore } from "./userSettingsStore";
import type { UserSettings } from "@/types/settings";

vi.mock("@/services/userSettingsAPI", () => ({ getUserSettings: vi.fn(), saveUserSettings: vi.fn() }));

const row = (metric: boolean): UserSettings => ({ metric });

beforeEach(() => {
  vi.resetAllMocks();
  vi.spyOn(console, "error").mockImplementation(() => undefined);
  useUserSettingsStore.setState({ metric: false });
});

it("keeps a choice made while the saved one was still loading", async () => {
  let finishLoading!: (settings: UserSettings) => void;
  vi.mocked(getUserSettings).mockReturnValue(
    new Promise((done) => {
      finishLoading = done;
    }),
  );
  vi.mocked(saveUserSettings).mockResolvedValue(row(true));

  const load = useUserSettingsStore.getState().fetchSettings("user");
  await useUserSettingsStore.getState().setMetric(true, "user");
  finishLoading(row(false));
  await load;

  expect(useUserSettingsStore.getState().metric).toBe(true);
});

it("goes back when the choice could not be saved", async () => {
  vi.mocked(saveUserSettings).mockRejectedValue(new Error("offline"));

  await useUserSettingsStore.getState().setMetric(true, "user");

  expect(useUserSettingsStore.getState().metric).toBe(false);
});
