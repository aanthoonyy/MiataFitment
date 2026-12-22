import { expect, it } from "vitest";

import { isRecoveryLink } from "./recoveryLink";

const PAGE = "https://example.test/reset-password";

it.each(["?code=abc", "?type=recovery", "#access_token=abc", "#type=recovery"])("recognises %s", (ending) => {
  expect(isRecoveryLink(PAGE + ending)).toBe(true);
});

it.each(["", "?code=", "?type=signup", "#section"])("ignores %j", (ending) => {
  expect(isRecoveryLink(PAGE + ending)).toBe(false);
});
