import React, { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { SparklesIcon } from '@heroicons/react/24/outline';
import { Badge, Button, PageHeader, Skeleton } from '../../components/ui';
import StatusChip from '../../components/StatusChip';
import useIntakeExtract, { INTAKE_FIELDS } from './useIntakeExtract';

const TONE = { extracted: 'success', missing: 'neutral', ambiguous: 'warning' };
const MAX_TXT_BYTES = 2 * 1024 * 1024;

const SAMPLE_REPORTS = [
  {
    id: '352ps-bpcu',
    label: '352PS · Supplemental BPCU report',
    text: 'AIRCRAFT N352PS CL600-2D24 HAD EXTERNAL POWER SWITCH INOP ON 2025-11-12. SUPPLEMENTAL REPORT FOR (AALA202504075792): TROUBLESHOT POWER SYSTEM AND REPLACED BUS POWER CONTROL UNIT (BPCU), PART 750-1001, JASC 2430. OPS CHECK GOOD.',
  },
  {
    id: '860nw-prox',
    label: '860NW · Door 2L proximity sensor',
    text: 'AIRBUS A330-223 N860NW REPORTED DOOR 2L MID CABIN ECAM WARNING IN FLIGHT ON 2025-06-15. FOUND PROXIMITY SENSOR 21MJ OUT OF RIG (JASC 5210). REPLACED PROXIMITY SENSOR AT DOOR 2L AND RIGGED PER AMM.',
  },
  {
    id: '508ae-partial',
    label: '508AE · Corrosion inspection (partial fields)',
    text: 'ROUTINE SCHEDULED INSPECTION FOUND SEAT TRACK CORROSION BETWEEN FS 581 AND FS 720 ON CRJ-700. TREATED AND BLENDED WITHIN LIMITS.',
  },
];

function FieldRow({ field, state, value, onChange }) {
  const stored = Boolean(field.send);
  const id = `intake-${field.name}`;
  const status = state?.status || 'missing';
  const Input = field.long ? 'textarea' : 'input';
  return (
    <div>
      <div className="flex flex-wrap items-center gap-2">
        <label htmlFor={id} className="halite-label">{field.label}</label>
        <Badge tone={TONE[status] || 'neutral'}>{status}</Badge>
        {!stored && <Badge>not stored by this form</Badge>}
      </div>
      <Input
        id={id}
        className={`halite-input ${field.name === 'JASCCode' ? 'font-mono' : ''}`}
        rows={field.long ? 4 : undefined}
        value={value}
        disabled={!stored}
        onChange={(e) => onChange(field.name, e.target.value)}
      />
      {state?.reason && <p className="mt-1 text-xs text-secondary">{state.reason}</p>}
    </div>
  );
}

export default function IntakeExtract() {
  const intake = useIntakeExtract();
  const [text, setText] = useState('');
  const [file, setFile] = useState(null);
  const [fileError, setFileError] = useState(null);
  const fileInputRef = useRef(null);

  const busy = intake.phase === 'extracting';
  const canExtract = !busy && !fileError && (file || text.trim());
  const missingRequired = INTAKE_FIELDS.filter((f) => f.required && !(intake.values[f.name] || '').trim());

  const clearFile = () => {
    setFile(null);
    setFileError(null);
    if (fileInputRef.current) fileInputRef.current.value = '';
  };

  const resetAll = () => {
    setText('');
    clearFile();
    intake.reset();
  };

  const onFileChange = (e) => {
    const chosen = e.target.files?.[0] || null;
    if (chosen && chosen.size > MAX_TXT_BYTES) {
      setFile(null);
      setFileError('Selected file exceeds 2 MB. Choose a smaller .txt report.');
      return;
    }
    setFileError(null);
    setFile(chosen);
  };

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mx-auto max-w-4xl space-y-6">
        <PageHeader
          title="Intake from free text"
          description="Paste a maintenance report or choose a .txt file. A local model proposes the twelve structured fields for your verification before saving. PDF files are not supported — paste text or upload .txt."
        />

        <section className="halite-card halite-tint-sky space-y-4 p-6">
          <div className="flex flex-wrap items-center gap-2 rounded-xl border border-theme bg-page/40 p-3">
            <span className="inline-flex items-center gap-1 text-xs font-medium text-primary">
              <SparklesIcon className="h-4 w-4 text-accent-ink dark:text-accent" aria-hidden="true" />
              Sample FAA narratives:
            </span>
            {SAMPLE_REPORTS.map((sample) => (
              <button
                key={sample.id}
                type="button"
                onClick={() => {
                  clearFile();
                  setText(sample.text);
                }}
                className="rounded-md border border-theme bg-surface px-2.5 py-1 text-xs font-medium text-primary transition hover:border-accent hover:text-accent-ink dark:hover:text-accent"
              >
                {sample.label}
              </button>
            ))}
          </div>

          <div>
            <label htmlFor="intake-text" className="halite-label">Report text</label>
            <textarea
              id="intake-text"
              rows={6}
              className="halite-input"
              value={text}
              disabled={Boolean(file)}
              onChange={(e) => setText(e.target.value)}
              placeholder="Paste the maintenance report here"
            />
          </div>
          <div className="space-y-2">
            <label htmlFor="intake-file" className="halite-label">Or a TXT file (up to 2 MB)</label>
            <div className="flex flex-wrap items-center gap-3">
              <input
                ref={fileInputRef}
                id="intake-file"
                type="file"
                accept=".txt,text/plain"
                onChange={onFileChange}
              />
              {file && (
                <Button size="sm" variant="ghost" onClick={clearFile} disabled={busy}>
                  Clear file
                </Button>
              )}
            </div>
            {fileError && (
              <p role="alert" className="text-xs text-red-700 dark:text-red-400">{fileError}</p>
            )}
          </div>
          <Button loading={busy} disabled={!canExtract} onClick={() => intake.extract({ text, file })}>
            {busy ? 'Extracting...' : 'Extract'}
          </Button>
          {intake.extractError && (
            <p role="alert" className="rounded-md bg-red-500/10 px-3 py-2 font-sans text-sm text-red-700 dark:text-red-400">
              {intake.extractError}
            </p>
          )}
          {busy && <Skeleton lines={3} />}
        </section>

        {intake.phase === 'ready' && !intake.created && (
          <section className="halite-card space-y-5 p-6">
            <h2 className="font-brand text-lg text-primary">Check the fields</h2>
            <p className="font-sans text-sm text-secondary">
              Confirming creates the record and runs the deployed conflict engine (calibrated policy is not wired
              into this step yet).
              {intake.meta?.truncated && ' The report was longer than the model reads; only the start was used.'}
            </p>
            {INTAKE_FIELDS.map((field) => (
              <FieldRow
                key={field.name}
                field={field}
                state={intake.fields?.[field.name]}
                value={intake.values[field.name] ?? ''}
                onChange={intake.setValue}
              />
            ))}
            {missingRequired.length > 0 && (
              <p className="font-sans text-sm text-secondary">
                Fill in before confirming: {missingRequired.map((f) => f.label).join(', ')}.
              </p>
            )}
            {intake.confirmError && (
              <p role="alert" className="rounded-md bg-red-500/10 px-3 py-2 font-sans text-sm text-red-700 dark:text-red-400">
                {intake.confirmError}
              </p>
            )}
            <div className="flex gap-3">
              <Button loading={intake.confirming} disabled={missingRequired.length > 0} onClick={intake.confirm}>
                {intake.confirming ? 'Creating...' : 'Confirm and create record'}
              </Button>
              <Button variant="outline" onClick={resetAll} disabled={intake.confirming}>Start over</Button>
            </div>
          </section>
        )}

        {intake.created && (
          <section className="halite-card halite-tint-emerald space-y-3 p-6" aria-live="polite">
            <h2 className="font-brand text-lg text-primary">Record created</h2>
            <p className="font-sans text-sm text-primary">
              Record id: <span className="font-mono">{intake.created.record_id}</span>
            </p>
            <div className="flex items-center gap-3">
              <StatusChip status={intake.created.status_applied || intake.created.route} />
              <span className="font-sans text-sm text-secondary">
                Routed to: <strong className="text-primary">{String(intake.created.route || '').replaceAll('_', ' ')}</strong>
              </span>
            </div>
            {intake.created.classification?.rationale && (
              <p className="font-sans text-sm text-secondary">{intake.created.classification.rationale}</p>
            )}
            {intake.created.route === 'needs_review' && (
              <Link to="/app/integrity/review" className="text-accent-ink dark:text-accent hover:underline">View in Review Queue →</Link>
            )}
            <div><Button variant="outline" onClick={resetAll}>Add another</Button></div>
          </section>
        )}
      </div>
    </div>
  );
}
