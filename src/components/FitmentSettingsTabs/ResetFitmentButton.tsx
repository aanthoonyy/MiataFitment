import { RotateCcw } from "lucide-react";

import { Button } from "@/components/ui/button";
import { STRINGS } from "@/i18n/strings";
import { useFitmentStore } from "@/stores";
import { replaceBuild } from "@/stores/replaceBuild";

const ResetFitmentButton = () => {
  const resetSettings = useFitmentStore((state) => state.resetSettings);

  return (
    <Button
      className="w-full"
      variant="ghost"
      onClick={() => replaceBuild(STRINGS.notices.fitmentReset, resetSettings)}
    >
      <RotateCcw className="h-4 w-4" />
      {STRINGS.settings.resetFitment}
    </Button>
  );
};

export default ResetFitmentButton;
