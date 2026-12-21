import type { JobProgress } from "./UploadPanel";

type Props = {
  jobId: string | null;
  progress: JobProgress;
};

function IdleGraphic() {
  return (
    <div className="idle-graphic" aria-hidden="true">
      <svg viewBox="0 0 280 140" fill="none">
        <defs>
          <linearGradient id="iqArea" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#F77E08" stopOpacity="0.28" />
            <stop offset="100%" stopColor="#F77E08" stopOpacity="0" />
          </linearGradient>
        </defs>
        <rect x="16" y="18" width="248" height="104" rx="16" fill="#F7F7F9" />
        <path
          d="M36 96 C60 90, 78 70, 102 74 C126 78, 140 98, 168 64 C196 30, 214 48, 248 40"
          stroke="#001A4D"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
        <path
          d="M36 96 C60 90, 78 70, 102 74 C126 78, 140 98, 168 64 C196 30, 214 48, 248 40 L248 110 L36 110 Z"
          fill="url(#iqArea)"
        />
        <circle cx="168" cy="64" r="4.5" fill="#F77E08" />
        <circle cx="248" cy="40" r="4.5" fill="#001A4D" />
      </svg>
    </div>
  );
}

function BusyLoader() {
  return (
    <div className="loader-wrap" aria-hidden="true">
      <div className="iq-loader">
        <div className="ring" />
        <div className="core" />
      </div>
      <div className="stats-mini">
        <span />
        <span />
        <span />
        <span />
        <span />
      </div>
    </div>
  );
}

export default function ReportView({ jobId, progress }: Props) {
  const busy = progress.busy;
  const ready = Boolean(jobId) && progress.status === "ready";

  if (!ready) {
    return (
      <section className="panel">
        <div className="panel-head">
          <h2>Report</h2>
          <span className="panel-note">{busy ? "Generating" : "Preview"}</span>
        </div>
        <div className="placeholder">
          <div className="placeholder-card">
            {busy ? <BusyLoader /> : <IdleGraphic />}
            <p className="lede">
              {busy ? "Analyzing results…" : "Upload data to generate a report."}
            </p>
          </div>
        </div>
      </section>
    );
  }

  const htmlUrl = `/api/jobs/${jobId}/report.html`;
  const htmlDownloadUrl = `/api/jobs/${jobId}/report.html?download=1`;
  const pdfUrl = `/api/jobs/${jobId}/report.pdf`;
  const docxUrl = `/api/jobs/${jobId}/report.docx`;
  const decision = progress.meta?.recommendation;

  return (
    <section className="panel">
      <div className="report-toolbar">
        <div>
          <h2 style={{ margin: 0 }}>Report</h2>
          {decision && (
            <div className="helper" style={{ marginTop: 4 }}>
              Decision: <strong>{decision}</strong>
              {progress.meta?.test_name ? ` · ${progress.meta.test_name}` : ""}
            </div>
          )}
        </div>
        <div className="actions report-downloads" style={{ marginTop: 0 }}>
          <a className="secondary-btn" href={htmlDownloadUrl}>
            Download HTML
          </a>
          <a className="secondary-btn" href={docxUrl}>
            Download Word
          </a>
          <a className="primary-btn" href={pdfUrl}>
            Download PDF
          </a>
        </div>
      </div>
      <div className="report-frame-wrap">
        <iframe className="report-frame" title="Generated report" src={htmlUrl} />
      </div>
    </section>
  );
}
