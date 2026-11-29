import { BodyLoadNotice } from "@/components/BodyLoadNotice";
import { RakeReadout } from "@/components/RakeReadout";
import { SupportDialog } from "@/components/SupportDialog";
import { useEffect } from "react";
import { useSearchParams } from "react-router-dom";

import Header from "@/components/Header";
import FitmentSettings from "@/components/FitmentSettings";
import { useUIStore } from "@/stores";
import { useFitmentStore } from "@/stores/fitmentStore";
import { useThreeScene } from "@/hooks/useThreeScene";
import { parseShareParams } from "@/utils/shareableUrl";

const VisualizerPage = () => {
  const isSettingsOpen = useUIStore((s) => s.isSettingsOpen);
  const loadConfig = useFitmentStore((s) => s.loadConfig);
  const [searchParams] = useSearchParams();

  useEffect(() => {
    if (searchParams.size === 0) return;
    const config = parseShareParams(searchParams);
    if (config) loadConfig(config);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  useThreeScene();

  return (
    <div className="aero-sky fixed inset-0 h-screen w-screen overflow-hidden">
      <div className="aero-bubble left-[8%] top-[22%] h-16 w-16" />
      <div className="aero-bubble left-[28%] top-[34%] h-8 w-8 [animation-delay:-3s]" />
      <div className="aero-bubble left-[42%] top-[12%] h-10 w-10 [animation-delay:-6s]" />

      <Header />

      <div id="three-container" className="absolute inset-0 z-0 overflow-hidden" />

      <BodyLoadNotice />
      <RakeReadout />
      <SupportDialog />

      {/* Floating glass panel; below the header on desktop, a bottom sheet on phones. */}
      <aside
        id="settings-panel"
        className={[
          "aero-glass fixed z-[60] overflow-hidden rounded-3xl",
          "inset-x-3 bottom-3 h-[55vh]",
          "sm:inset-x-auto sm:bottom-4 sm:right-4 sm:top-20 sm:h-auto sm:w-[370px]",
          "transition-all duration-300 ease-out",
          isSettingsOpen
            ? "translate-y-0 opacity-100 sm:translate-x-0"
            : "pointer-events-none translate-y-[110%] opacity-0 sm:translate-x-[110%] sm:translate-y-0",
        ].join(" ")}
      >
        <FitmentSettings />
      </aside>
    </div>
  );
};

export default VisualizerPage;
