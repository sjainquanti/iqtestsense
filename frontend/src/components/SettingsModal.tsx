import { FormEvent, useEffect, useState } from "react";

export type Settings = {
  provider: "openai" | "anthropic";
  model: string;
  openai_model: string;
  anthropic_model: string;
  api_key_set: boolean;
  api_key_masked: string;
};

type Props = {
  open: boolean;
  onClose: () => void;
  onSaved: (settings: Settings) => void;
};

export default function SettingsModal({ open, onClose, onSaved }: Props) {
  const [provider, setProvider] = useState<"openai" | "anthropic">("openai");
  const [model, setModel] = useState("gpt-4o-mini");
  const [apiKey, setApiKey] = useState("");
  const [masked, setMasked] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setError(null);
    fetch("/api/settings")
      .then((r) => r.json())
      .then((data: Settings) => {
        setProvider(data.provider);
        setModel(data.model);
        setMasked(data.api_key_masked || "");
        setApiKey("");
      })
      .catch(() => setError("Could not load settings"));
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const body: Record<string, string> = { provider, model };
      if (apiKey.trim()) body.api_key = apiKey.trim();
      const res = await fetch("/api/settings", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!res.ok) throw new Error(await res.text());
      const data = (await res.json()) as Settings;
      onSaved(data);
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Save failed");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose} role="presentation">
      <div
        className="modal"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-labelledby="settings-title"
      >
        <h2 id="settings-title">Settings</h2>
        <p className="hint">Optional LLM key for narrative. Metrics are always calculated in code.</p>
        <form onSubmit={onSubmit}>
          <label htmlFor="provider">Provider</label>
          <select
            id="provider"
            value={provider}
            onChange={(e) => {
              const next = e.target.value as "openai" | "anthropic";
              setProvider(next);
              setModel(next === "openai" ? "gpt-4o-mini" : "claude-3-5-haiku-latest");
            }}
          >
            <option value="openai">OpenAI</option>
            <option value="anthropic">Claude</option>
          </select>

          <label htmlFor="model">Model</label>
          <input id="model" type="text" value={model} onChange={(e) => setModel(e.target.value)} />

          <label htmlFor="apiKey">API key {masked ? `(saved ${masked})` : ""}</label>
          <input
            id="apiKey"
            type="password"
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
            placeholder={masked ? "Leave blank to keep" : "sk-..."}
            autoComplete="off"
          />

          {error && <div className="status error">{error}</div>}

          <div className="modal-actions">
            <button type="button" className="ghost-btn" onClick={onClose}>
              Cancel
            </button>
            <button type="submit" className="primary-btn" disabled={saving}>
              {saving ? (
                <>
                  <span className="btn-spinner" aria-hidden="true" /> Saving…
                </>
              ) : (
                "Save"
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
