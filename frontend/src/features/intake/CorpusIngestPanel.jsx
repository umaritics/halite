import { useState } from 'react';
import { maintenanceAPI } from '../../api/client';
import { describeLoadError } from '../../utils/loadError';
import { Button, ConfirmDialog } from '../../components/ui';
import IngestResult from './IngestResult';

// Admin-only: the path is read on the API server and written to the graph, so the
// run needs an explicit confirmation.
export default function CorpusIngestPanel() {
  const [path, setPath] = useState('data/processed/sdr_poc_corpus.csv');
  const [limit, setLimit] = useState('');
  const [confirming, setConfirming] = useState(false);
  const [running, setRunning] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  const parsedLimit = limit.trim() ? parseInt(limit.trim(), 10) : null;
  const limitInvalid = limit.trim() !== '' && (!Number.isFinite(parsedLimit) || parsedLimit <= 0);
  const pathMissing = !path.trim();

  const runIngest = async () => {
    setConfirming(false);
    if (pathMissing || limitInvalid) return;
    setRunning(true);
    setResult(null);
    setError(null);
    try {
      const payload = { csv_path: path.trim() };
      if (parsedLimit) payload.limit = parsedLimit;
      const { data } = await maintenanceAPI.ingest(payload);
      setResult(data);
    } catch (err) {
      setError(describeLoadError(err).message);
    } finally {
      setRunning(false);
    }
  };

  return (
    <section className="halite-card halite-tint-violet p-6">
      <h2 className="font-brand text-lg text-primary">Corpus Ingest (server file)</h2>
      <p className="mb-4 mt-1 font-sans text-sm text-secondary">
        Import a CSV that is already on the API server. The path is read on the server, not on your computer.
      </p>

      <div className="mb-4 grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="ingest-path" className="halite-label">CSV Path</label>
          <input
            id="ingest-path"
            value={path}
            onChange={(e) => setPath(e.target.value)}
            className="halite-input font-mono text-xs"
            placeholder="data/processed/sdr_poc_corpus.csv"
          />
        </div>
        <div>
          <label htmlFor="ingest-limit" className="halite-label">Row Limit (Optional)</label>
          <input
            id="ingest-limit"
            type="number"
            min={1}
            value={limit}
            onChange={(e) => setLimit(e.target.value)}
            className="halite-input"
            placeholder="e.g. 150"
          />
          {limitInvalid && (
            <p className="mt-1 text-xs text-red-700 dark:text-red-400">Row limit must be a positive integer.</p>
          )}
        </div>
      </div>

      <Button onClick={() => setConfirming(true)} loading={running} disabled={pathMissing || limitInvalid}>
        {running ? 'Ingesting...' : 'Ingest Corpus'}
      </Button>

      {error && (
        <p role="alert" className="mt-4 rounded-md bg-red-500/10 px-3 py-2 font-sans text-sm text-red-700 dark:text-red-400">
          {error}
        </p>
      )}
      {result && <IngestResult result={result} />}

      <ConfirmDialog
        open={confirming}
        title="Ingest this server file?"
        confirmLabel="Run ingest"
        onConfirm={runIngest}
        onCancel={() => setConfirming(false)}
      >
        <p>
          This reads <span className="font-mono">{path || '(no path)'}</span> on the API server
          {parsedLimit ? ` (first ${parsedLimit} rows)` : ''} and writes its records to the connected graph.
        </p>
      </ConfirmDialog>
    </section>
  );
}
