import { useEffect, useState } from "react";
import appLogo from "./assets/iqtestsense-logo.png";
import iquantiLogo from "./assets/iquanti-logo.png";
import ReportView from "./components/ReportView";
import SettingsModal, { Settings } from "./components/SettingsModal";
import UploadPanel, { JobProgress } from "./components/UploadPanel";

const idleProgress: JobProgress = {
  status: null,
  meta: null,
  busy: false,
  error: null,
};

export default function App() {
  const [jobId, setJobId] = useState<string | null>(null);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [settings, setSettings] = useState<Settings | null>(null);
  const [progress, setProgress] = useState<JobProgress>(idleProgress);

  useEffect(() => {
    fetch("/api/settings")
      .then((r) => r.json())
      .then((data: Settings) => setSettings(data))
      .catch(() => undefined);
  }, []);

  return (
    <div className="app">
      <header className="topbar">
        <img className="app-logo" src={appLogo} alt="iQTestSense — Beyond Numbers. Better Decisions." />
        <div className="top-actions">
          <span className={`chip ${settings?.api_key_set ? "ok" : ""}`}>
            <span className="dot" aria-hidden="true" />
            {settings?.api_key_set ? "LLM connected" : "Ready"}
          </span>
          <button className="ghost-btn" onClick={() => setSettingsOpen(true)}>
            Settings
          </button>
          <img className="brand-logo" src={iquantiLogo} alt="iQuanti" />
        </div>
      </header>

      <div className="layout">
        <UploadPanel
          onJobReady={(id) => setJobId(id || null)}
          onProgress={setProgress}
        />
        <ReportView jobId={jobId} progress={progress} />
      </div>

      <SettingsModal
        open={settingsOpen}
        onClose={() => setSettingsOpen(false)}
        onSaved={setSettings}
      />
    </div>
  );
}
