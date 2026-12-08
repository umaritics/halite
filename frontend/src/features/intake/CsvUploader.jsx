import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { ArrowDownTrayIcon, CloudArrowUpIcon, DocumentTextIcon } from '@heroicons/react/24/outline';
import { maintenanceAPI } from '../../api/client';
import { describeLoadError } from '../../utils/loadError';
import { Button } from '../../components/ui';
import IngestResult from './IngestResult';

// Mirrors the backend default MAX_UPLOAD_MB (backend/config.py); the server still enforces its own limit (HTTP 413).
export const MAX_UPLOAD_MB = 10;
const ACCEPT = { 'text/csv': ['.csv'], 'application/vnd.ms-excel': ['.csv'] };

const SAMPLE_FAA_CSV = [
  'OperatorControlNumber,DifficultyDate,SubmissionDate,RegistryNNumber,AircraftMake,AircraftModel,PartName,JASCCode,Discrepancy',
  'SWIA2025091876593,09/18/2025,2025-09-20T00:00:00Z,N813SK,CNDAIR,CL6002D24,INTERCOSTAL,5313,FOUND CORROSION ON PAX DOOR SURROUND INTERCOSTAL WEB.',
  'SWIA2025091976594,09/19/2025,2025-09-21T00:00:00Z,N813SK,CNDAIR,CL6002D24,SLAT TRACK,2780,RIGHT WING SLAT TRACK 1-2 LOWER FACE CORROSION AND ROLLER WEAR.',
  'AALA202504075792,04/07/2025,2025-04-08T00:00:00Z,N508AE,CNDAIR,CL6002C10,SEAT TRACK,5350,CABIN FLOOR SEAT TRACK CORROSION BETWEEN FS 581 AND FS 720.',
  'DALA202506150123,06/15/2025,2025-06-16T00:00:00Z,N860NW,AIRBUS,A330223,PROXIMITY SENSOR,5210,DOOR 2L MID CABIN ECAM INDICATION MESSAGE; PROX SENSOR OUT OF RIG.',
  'AALA202504115801,04/11/2025,2025-04-12T00:00:00Z,N352PS,CNDAIR,CL6002D24,CONTROL UNIT,2430,SUPPLEMENTAL REPORT FOR (AALA202504075792) REPLACED BPCU CONTROL UNIT.',
].join('\n');

const REJECTIONS = {
  'file-too-large': `That file is larger than ${MAX_UPLOAD_MB} MB.`,
  'file-invalid-type': 'Only .csv files can be ingested.',
  'too-many-files': 'Choose one file at a time.',
};

const fmtSize = (bytes) => (bytes < 1024 * 1024 ? `${Math.max(1, Math.round(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`);

const FILE_HINT = 'Check that the file is a CSV with a header row and the required columns, then try again.';
function uploadMessage(d) {
  if (d.kind === 'network') {
    return `The upload failed and the server sent no readable reply. The API may be unreachable, or it could not read the file. ${FILE_HINT}`;
  }
  if (d.kind === 'server') return `${d.message} ${FILE_HINT}`;
  return d.message;
}

export default function CsvUploader() {
  const [file, setFile] = useState(null);
  const [previewRows, setPreviewRows] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const [done, setDone] = useState(null);

  const onDrop = useCallback((accepted, rejected) => {
    setDone(null);
    setPreviewRows([]);
    if (rejected.length) {
      const code = rejected[0].errors?.[0]?.code;
      setError(REJECTIONS[code] || 'That file cannot be ingested.');
      return;
    }
    setError(null);
    const chosen = accepted[0];
    if (chosen) {
      setFile(chosen);
      if (typeof chosen.slice === 'function') {
        chosen.slice(0, 8192).text().then((chunk) => {
          const lines = chunk.split(/\r?\n/).filter((l) => l.trim()).slice(0, 6);
          setPreviewRows(lines.map((l) => l.split(',').slice(0, 5)));
        }).catch(() => {});
      }
    }
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPT,
    maxFiles: 1,
    maxSize: MAX_UPLOAD_MB * 1024 * 1024,
    disabled: busy,
  });

  const downloadSample = () => {
    const blob = new Blob([SAMPLE_FAA_CSV], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'halite_sample_faa_sdr_5rows.csv';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  };

  const submit = async () => {
    setBusy(true);
    setError(null);
    setDone(null);
    try {
      const body = new FormData();
      body.append('file', file);
      const { data } = await maintenanceAPI.ingestFile(body);
      setDone({ name: file.name, result: data });
      setFile(null);
      setPreviewRows([]);
    } catch (err) {
      const d = describeLoadError(err);
      setError(uploadMessage(d));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <div className="mb-3 flex justify-end">
        <Button size="sm" variant="ghost" onClick={downloadSample}>
          <ArrowDownTrayIcon className="h-4 w-4" aria-hidden="true" />
          Download 5-row sample FAA CSV
        </Button>
      </div>

      <div
        {...getRootProps()}
        className={`cursor-pointer rounded-xl border-2 border-dashed p-8 text-center transition ${
          isDragActive ? 'border-accent bg-accent/5' : 'border-theme bg-page/40 hover:border-accent hover:bg-surface'
        } ${busy ? 'pointer-events-none opacity-60' : ''}`}
      >
        <input {...getInputProps({ 'aria-label': 'CSV file' })} />
        <CloudArrowUpIcon className="mx-auto h-10 w-10 text-accent/70" aria-hidden="true" />
        <p className="mt-2 font-sans text-sm text-primary">
          {isDragActive ? 'Drop the file here…' : 'Drag & drop a CSV, or click to browse'}
        </p>
        <p className="mt-1 font-sans text-xs text-secondary">.csv only — max {MAX_UPLOAD_MB} MB</p>
      </div>

      {file && (
        <div id="csv-selected" className="mt-4 space-y-3">
          <div className="flex flex-wrap items-center gap-3 font-sans text-sm text-primary">
            <DocumentTextIcon className="h-5 w-5 text-accent" aria-hidden="true" />
            <span>{file.name}</span>
            <span className="text-secondary">{fmtSize(file.size)}</span>
            <Button onClick={submit} loading={busy}>
              {busy ? 'Ingesting…' : 'Ingest this file'}
            </Button>
            <Button
              variant="ghost"
              onClick={() => {
                setFile(null);
                setPreviewRows([]);
              }}
              disabled={busy}
            >
              Choose a different file
            </Button>
          </div>
          {previewRows.length > 1 && (
            <div className="overflow-x-auto rounded-lg border border-theme">
              <table className="w-full text-left text-xs">
                <caption className="px-3 py-1.5 text-left font-medium text-secondary">CSV preview (first rows)</caption>
                <tbody>
                  {previewRows.map((cols, ri) => (
                    <tr key={ri} className={ri === 0 ? 'border-b border-theme bg-surface-alt/60 font-medium text-primary' : 'border-b border-theme/50 text-secondary'}>
                      {cols.map((cell, ci) => (
                        <td key={ci} className="truncate px-3 py-1.5 font-mono max-w-[14rem]">{cell}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
      <p className="mt-3 font-sans text-xs text-secondary">
        Ingesting writes to the connected graph. Uploading the same file again is safe: records already stored are
        counted as already in graph and left unchanged.
      </p>

      {error && (
        <p role="alert" className="mt-4 rounded-md bg-red-500/10 px-3 py-2 font-sans text-sm text-red-700 dark:text-red-400">
          {error}
        </p>
      )}
      {done && (
        <>
          <p className="mt-4 font-sans text-sm text-secondary">
            Ingested <span className="text-primary">{done.name}</span>
          </p>
          <IngestResult result={done.result} />
        </>
      )}
    </div>
  );
}
