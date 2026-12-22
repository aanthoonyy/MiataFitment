import { useState } from "react";

import { STRINGS, t } from "@/i18n/strings";
import { errorMessage } from "@/utils/errorMessage";

export interface AuthStatus {
  type: "success" | "error";
  text: string;
}

/** Runs one sign-in request at a time and keeps what to tell the visitor about it. */
export function useAuthAction() {
  const [status, setStatus] = useState<AuthStatus | null>(null);
  const [loading, setLoading] = useState(false);

  // The action returns its success message; anything it throws becomes the error.
  const run = async (action: () => Promise<string>): Promise<boolean> => {
    setLoading(true);
    setStatus(null);
    try {
      setStatus({ type: "success", text: await action() });
      return true;
    } catch (error) {
      setStatus({ type: "error", text: t(STRINGS.auth.errorDetail, { message: errorMessage(error) }) });
      return false;
    } finally {
      setLoading(false);
    }
  };

  return { status, loading, run, clearStatus: () => setStatus(null) };
}
