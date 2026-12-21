import { DragEvent, KeyboardEvent, useRef, useState } from "react";

export type ExperimentOption = { id: string; name: string };

export type JobProgress = {
  status: string | null;
  meta: {
    recommendation?: string;
    test_name?: string;
    narrative_source?: string;
    quality_critical?: number;
    quality_warnings?: number;
  } | null;
  busy: boolean;
  error: string | null;
};

type Props = {
  onJobReady: (jobId: string) => void;
  onProgress: (progress: JobProgress) => void;
};

const STATUS_LABELS: Record<string, string> = {
  queued: "Queued",
  ingesting: "Ingesting",
  analyzing: "Analyzing",
  writing: "Writing",
  ready: "Ready",
  failed: "Failed",
};

const PIPELINE = ["queued", "ingesting", "analyzing", "writing", "ready"] as const;

export default function UploadPanel({ onJobReady, onProgress }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [brief, setBrief] = useState("");
  const [experiments, setExperiments] = useState<ExperimentOption[]>([]);
  const [testId, setTestId] = useState("");
  const [dragging, setDragging] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [inspecting, setInspecting] = useState(false);
  const [meta, setMeta] = useState<JobProgress["meta"]>(null);

  function publish(next: Partial<JobProgress>) {
    onProgress({
      status: next.status !== undefined ? next.status : status,
      meta: next.meta !== undefined ? next.meta : meta,
      busy: next.busy !== undefined ? next.busy : busy,
      error: next.error !== undefined ? next.error : error,
    });
  }

  async function handleFile(next: File | null) {
    setFile(next);
    setExperiments([]);
    setTestId("");
    setError(null);
    publish({ error: null });
    if (!next) {
      setInspecting(false);
      return;
    }
    setInspecting(true);
    const body = new FormData();
    body.append("file", next);
    try {
      const res = await fetch("/api/inspect", { method: "POST", body });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      const list = (data.experiments ||
        (data.tests || []).map((id: string) => ({ id, name: id }))) as ExperimentOption[];
      setExperiments(list);
      if (list.length) setTestId(list[0].id);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Could not read file";
      setError(message);
      publish({ error: message });
    } finally {
      setInspecting(false);
    }
  }

  function onDrop(e: DragEvent) {
    e.preventDefault();
    setDragging(false);
    const f = e.dataTransfer.files?.[0];
    if (f) void handleFile(f);
  }

  function onKeyActivate(e: KeyboardEvent<HTMLDivElement>) {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      inputRef.current?.click();
    }
  }

  async function poll(jobId: string) {
    for (;;) {
      const res = await fetch(`/api/jobs/${jobId}`);
      const data = await res.json();
      setStatus(data.status);
      setMeta(data.meta || null);
      publish({ status: data.status, meta: data.meta || null, busy: true, error: null });
      if (data.status === "ready") {
        onJobReady(jobId);
        setBusy(false);
        publish({ status: "ready", meta: data.meta || null, busy: false, error: null });
        return;
      }
      if (data.status === "failed") {
        const message = data.error || "Job failed";
        setError(message);
        setBusy(false);
        publish({ status: "failed", busy: false, error: message });
        return;
      }
      await new Promise((r) => setTimeout(r, 700));
    }
  }

  async function onGenerate() {
    if (!file) {
      const message = "Upload a file first.";
      setError(message);
      publish({ error: message });
      return;
    }
    setBusy(true);
    setError(null);
    setStatus("queued");
    setMeta(null);
    onJobReady("");
    publish({ status: "queued", meta: null, busy: true, error: null });
    const body = new FormData();
    body.append("file", file);
    body.append("brief", brief);
    if (testId) body.append("test_id", testId);
    try {
      const res = await fetch("/api/jobs", { method: "POST", body });
      if (!res.ok) throw new Error(await res.text());
      const data = await res.json();
      await poll(data.id);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Generate failed";
      setError(message);
      setBusy(false);
      publish({ status: "failed", busy: false, error: message });
    }
  }

  const stageIndex = status ? PIPELINE.indexOf(status as (typeof PIPELINE)[number]) : -1;

  return (
    <section className="panel">
      <div className="panel-head">
        <h2>Input</h2>
        <span className="panel-note">Excel / CSV</span>
      </div>

      <div className="steps" aria-hidden="true">
        <div className={`step ${file ? "done" : "active"}`}>
          <strong>1. Upload</strong>
          <span>Test results</span>
        </div>
        <div className={`step ${busy || status === "ready" ? "done" : file ? "active" : ""}`}>
          <strong>2. Analyze</strong>
          <span>Stats & quality</span>
        </div>
        <div className={`step ${status === "ready" ? "done" : busy ? "active" : ""}`}>
          <strong>3. Report</strong>
          <span>Preview / export</span>
        </div>
      </div>

      <div
        className={`dropzone ${dragging ? "active" : ""}`}
        role="button"
        tabIndex={0}
        aria-label="Upload Excel or CSV file"
        onClick={() => inputRef.current?.click()}
        onKeyDown={onKeyActivate}
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
      >
        <div className="dropzone-icon" aria-hidden="true">↑</div>
        <strong>Drop file here</strong>
        <span>.xlsx / .csv</span>
      </div>
      <input
        ref={inputRef}
        type="file"
        accept=".xlsx,.xls,.csv"
        className="sr-only"
        onChange={(e) => void handleFile(e.target.files?.[0] || null)}
      />

      {file && (
        <div className="file-row">
          <div className="file-chip" title={file.name}>
            {file.name}
          </div>
          <button
            type="button"
            className="linkish"
            disabled={inspecting || busy}
            onClick={() => {
              setFile(null);
              setExperiments([]);
              setTestId("");
              setInspecting(false);
              if (inputRef.current) inputRef.current.value = "";
            }}
          >
            Clear
          </button>
        </div>
      )}

      {inspecting && (
        <div className="inspect-loading" role="status" aria-live="polite">
          <span className="inline-spinner" aria-hidden="true" />
          <div>
            <strong>Reading file…</strong>
            <span>Preparing the Test list</span>
          </div>
        </div>
      )}

      {!inspecting && experiments.length > 0 && (
        <>
          <label htmlFor="testId">Test</label>
          <select id="testId" value={testId} onChange={(e) => setTestId(e.target.value)}>
            {experiments.map((t) => (
              <option key={t.id} value={t.id}>
                {t.name !== t.id ? `${t.id} — ${t.name}` : t.id}
              </option>
            ))}
          </select>
        </>
      )}

      <label htmlFor="brief">Brief (optional)</label>
      <textarea
        id="brief"
        value={brief}
        onChange={(e) => setBrief(e.target.value)}
        placeholder="Objective, hypothesis, audience…"
      />

      <div className="actions">
        <button
          className="primary-btn"
          disabled={busy || inspecting || !file || (experiments.length > 0 && !testId)}
          onClick={() => void onGenerate()}
        >
          {busy ? (
            <>
              <span className="btn-spinner" aria-hidden="true" /> Generating…
            </>
          ) : inspecting ? (
            <>
              <span className="btn-spinner" aria-hidden="true" /> Reading file…
            </>
          ) : (
            "Generate report"
          )}
        </button>
      </div>

      {status && (
        <div className={`status ${status === "ready" ? "ready" : status === "failed" ? "error" : "busy"}`}>
          <div>
            <strong>{STATUS_LABELS[status] || status}</strong>
            {meta?.recommendation ? ` · ${meta.recommendation}` : ""}
          </div>
          {busy && (
            <div className="progress-track" aria-hidden="true">
              <div className="progress-bar" />
            </div>
          )}
          <div className="progress-steps">
            {PIPELINE.map((step, idx) => {
              const cls =
                status === "failed"
                  ? ""
                  : status === "ready" || idx < stageIndex
                    ? "done"
                    : idx === stageIndex
                      ? "on"
                      : "";
              return (
                <span key={step} className={`progress-pill ${cls}`}>
                  {STATUS_LABELS[step]}
                </span>
              );
            })}
          </div>
        </div>
      )}
      {error && <div className="status error">{error}</div>}
    </section>
  );
}
