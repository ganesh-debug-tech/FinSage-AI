import { useEffect, useRef, useState } from "react";

import { getApiErrorMessage } from "../services/api.js";
import { importTransactions } from "../services/transactions.js";

const TEMPLATE =
  "date,amount,description,type,category\n" +
  "2026-12-01,250,Uber ride to office,expense,\n" +
  "2026-12-02,75000,Monthly salary,income,\n";

export default function ImportTransactionsModal({ open, onClose, onImported }) {
  const [csvText, setCsvText] = useState("");
  const [fileName, setFileName] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [importing, setImporting] = useState(false);
  const fileInputRef = useRef(null);

  useEffect(() => {
    if (!open) return;
    setCsvText("");
    setFileName("");
    setError("");
    setResult(null);
    setImporting(false);
  }, [open]);

  useEffect(() => {
    if (!open) return undefined;
    function handleKey(event) {
      if (event.key === "Escape" && !importing) onClose();
    }
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [open, importing, onClose]);

  if (!open) return null;

  function handleFile(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      setCsvText(String(reader.result ?? ""));
      setFileName(file.name);
      setResult(null);
      setError("");
    };
    reader.onerror = () => setError("Unable to read that file.");
    reader.readAsText(file);
  }

  function loadTemplate() {
    setCsvText(TEMPLATE);
    setFileName("");
    setResult(null);
    setError("");
  }

  async function handleSubmit(event) {
    event.preventDefault();
    if (!csvText.trim()) {
      setError("Paste CSV text or choose a CSV file first.");
      return;
    }
    setError("");
    setImporting(true);
    try {
      const data = await importTransactions(csvText);
      setResult(data);
      onImported();
    } catch (err) {
      setError(getApiErrorMessage(err, "Unable to import these transactions."));
    } finally {
      setImporting(false);
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-black/70 p-4 backdrop-blur-sm sm:items-center"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !importing) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="import-modal-title"
        className="max-h-[92vh] w-full max-w-xl overflow-y-auto rounded-2xl border border-white/10 bg-ink-900 p-6 shadow-2xl"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.18em] text-brand-400">
              Bulk import
            </p>
            <h2 id="import-modal-title" className="mt-1 text-xl font-bold text-white">
              Import transactions from CSV
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            disabled={importing}
            aria-label="Close"
            className="rounded-lg px-2 py-1 text-slate-400 transition hover:bg-white/5 hover:text-white disabled:opacity-50"
          >
            ✕
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          {error && (
            <p
              role="alert"
              className="rounded-xl border border-rose-400/20 bg-rose-400/5 px-3 py-2 text-sm text-rose-300"
            >
              {error}
            </p>
          )}

          <div className="flex flex-wrap items-center gap-2">
            <input
              ref={fileInputRef}
              type="file"
              accept=".csv,text/csv"
              onChange={handleFile}
              className="hidden"
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="rounded-xl border border-white/10 bg-white/5 px-3.5 py-2 text-sm font-semibold text-slate-200 transition hover:bg-white/10"
            >
              Choose file
            </button>
            <button
              type="button"
              onClick={loadTemplate}
              className="rounded-xl px-3 py-2 text-xs font-semibold text-brand-300 transition hover:bg-brand-500/10"
            >
              Use sample template
            </button>
            {fileName && (
              <span className="text-xs text-slate-500">{fileName}</span>
            )}
          </div>

          <div>
            <label
              htmlFor="csv-text"
              className="mb-1.5 block text-sm font-medium text-slate-300"
            >
              CSV text
            </label>
            <textarea
              id="csv-text"
              rows={7}
              value={csvText}
              onChange={(event) => setCsvText(event.target.value)}
              placeholder="date,amount,description,type,category"
              className="w-full resize-y rounded-xl border border-white/10 bg-ink-850 px-3.5 py-2.5 font-mono text-xs text-white outline-none transition placeholder:text-slate-600 focus:border-brand-500/70 focus:ring-2 focus:ring-brand-500/20"
            />
            <p className="mt-1.5 text-xs text-slate-500">
              Required columns: date and amount. Optional: description, type
              (expense/income) and category. Up to 2000 rows. Dates default to
              YYYY-MM-DD.
            </p>
          </div>

          {result && (
            <div className="rounded-xl border border-mint-400/20 bg-mint-400/5 px-4 py-3 text-sm text-slate-300">
              <p className="font-semibold text-mint-400">
                Imported {result.imported} transaction
                {result.imported === 1 ? "" : "s"}.
              </p>
              {result.skipped > 0 && (
                <p className="mt-1 text-slate-400">
                  {result.skipped} row{result.skipped === 1 ? "" : "s"} skipped.
                </p>
              )}
              {result.errors.length > 0 && (
                <ul className="mt-2 list-inside list-disc space-y-0.5 text-xs text-rose-300">
                  {result.errors.slice(0, 5).map((message) => (
                    <li key={message}>{message}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              disabled={importing}
              className="rounded-xl border border-white/10 bg-white/5 px-4 py-2.5 text-sm font-semibold text-slate-200 transition hover:bg-white/10 disabled:opacity-60"
            >
              {result ? "Done" : "Cancel"}
            </button>
            <button
              type="submit"
              disabled={importing}
              className="flex items-center gap-2 rounded-xl bg-brand-500 px-4 py-2.5 text-sm font-semibold text-white shadow-lg shadow-brand-600/30 transition hover:bg-brand-600 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {importing && (
                <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
              )}
              {importing ? "Importing…" : "Import transactions"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
