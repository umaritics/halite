import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Badge, Button, PageHeader, Skeleton } from '../../components/ui';
import StatusChip from '../../components/StatusChip';
import useIntakeExtract, { INTAKE_FIELDS } from './useIntakeExtract';

const TONE = { extracted: 'success', missing: 'neutral', ambiguous: 'warning' };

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

  const busy = intake.phase === 'extracting';
  const canExtract = !busy && (file || text.trim());
  const missingRequired = INTAKE_FIELDS.filter((f) => f.required && !(intake.values[f.name] || '').trim());

  return (
    <div className="h-full overflow-y-auto">
      <div className="px-6 pt-4">
        <PageHeader
          title="Intake from free text"
          description="Paste a report or choose a .txt file. A local model proposes the twelve fields; you check them before anything is saved. PDF upload is not available (the PDF library was removed in the dependency cleanup)."
        />
      </div>
      <div className="mx-auto max-w-4xl space-y-8 p-6">
        <section className="halite-card space-y-4 p-6">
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
          <div>
            <label htmlFor="intake-file" className="halite-label">Or a TXT file (up to 2 MB)</label>
            <input
              id="intake-file"
              type="file"
              accept=".txt,text/plain"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </div>
          <Button loading={busy} disabled={!canExtract} onClick={() => intake.extract({ text, file })}>
            {busy ? 'Extracting...' : 'Extract'}
          </Button>
          {intake.extractError && (
            <p role="alert" className="rounded-md bg-red-500/10 px-3 py-2 font-sans text-sm text-red-400">
              {intake.extractError}
            </p>
          )}
          {busy && <Skeleton lines={3} />}
        </section>

        {intake.phase === 'ready' && !intake.created && (
          <section className="halite-card space-y-5 p-6">
            <h3 className="font-brand text-primary">Check the fields</h3>
            <p className="font-sans text-sm text-secondary">
              Confirming creates the record and runs the conflict engine as deployed, which applies rule R1 first. The
              calibrated policy is not wired into the engine yet, so this step does not use it.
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
              <p role="alert" className="rounded-md bg-red-500/10 px-3 py-2 font-sans text-sm text-red-400">
                {intake.confirmError}
              </p>
            )}
            <div className="flex gap-3">
              <Button loading={intake.confirming} disabled={missingRequired.length > 0} onClick={intake.confirm}>
                {intake.confirming ? 'Creating...' : 'Confirm and create record'}
              </Button>
              <Button variant="outline" onClick={intake.reset} disabled={intake.confirming}>Start over</Button>
            </div>
          </section>
        )}

        {intake.created && (
          <section className="halite-card space-y-3 p-6" aria-live="polite">
            <h3 className="font-brand text-primary">Record created</h3>
            <p className="font-sans text-sm text-primary">
              Record id: <span className="font-mono">{intake.created.record_id}</span>
            </p>
            <div className="flex items-center gap-3">
              <StatusChip status={intake.created.status_applied || intake.created.route} />
              <span className="font-sans text-sm text-secondary">
                Routed to: <strong className="text-primary">{intake.created.route}</strong>
              </span>
            </div>
            {intake.created.classification?.rationale && (
              <p className="font-sans text-sm text-secondary">{intake.created.classification.rationale}</p>
            )}
            {intake.created.route === 'needs_review' && (
              <Link to="/app/review-queue" className="text-accent hover:underline">View in Review Queue</Link>
            )}
            <div><Button variant="outline" onClick={intake.reset}>Add another</Button></div>
          </section>
        )}
      </div>
    </div>
  );
}
