import { BodyLoadNotice } from "@/components/BodyLoadNotice";
import { CarLoadingNotice } from "@/components/CarLoadingNotice";
import { Notice } from "@/components/Notice";
import { RakeReadout } from "@/components/RakeReadout";
import { SupportDialog } from "@/components/SupportDialog";
import { useEffect, useRef } from "react";
import { useSearchParams } from "react-router-dom";

import Header from "@/components/Header";
import FitmentSettings from "@/components/FitmentSettings";
import { useUIStore } from "@/stores";
import { useFitmentStore } from "@/stores/fitmentStore";
import { useThreeScene } from "@/hooks/useThreeScene";
import { STRINGS } from "@/i18n/strings";
import { replaceBuild } from "@/stores/replaceBuild";
import { parseShareParams } from "@/utils/shareableUrl";

const VisualizerPage = () => {
  const isSettingsOpen = useUIStore((s) => s.isSettingsOpen);
  const loadConfig = useFitmentStore((s) => s.loadConfig);
  const [searchParams, setSearchParams] = useSearchParams();

  const hasOpenedLink = useRef(false);

  // Opens a shared link once, then drops it from the address bar so a reload
  // keeps whatever has been changed since.
  useEffect(() => {
    if (hasOpenedLink.current) return;
    const config = parseShareParams(searchParams);
    if (!config) return;
    hasOpenedLink.current = true;
    replaceBuild(STRINGS.notices.openedSharedBuild, () => loadConfig(config));
    setSearchParams({}, { replace: true });
  }, [searchParams, setSearchParams, loadConfig]);

  useThreeScene();

  return (
    <div className="aero-sky fixed inset-0 h-screen w-screen overflow-hidden">
      <Header />

      <div id="three-container" className="absolute inset-0 z-0 overflow-hidden" />

      <BodyLoadNotice />
      <CarLoadingNotice />
      <Notice />
      <RakeReadout />
      <SupportDialog />

      {/* Floating glass panel; below the header on desktop, a bottom sheet on phones. */}
      <aside
        id="settings-panel"
        // React 18 has no `inert` prop; without it the hidden panel still takes Tab.
        {...(isSettingsOpen ? {} : { inert: "" })}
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
