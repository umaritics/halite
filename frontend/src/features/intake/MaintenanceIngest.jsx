import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { SparklesIcon } from '@heroicons/react/24/outline';
import CsvUploader from './CsvUploader';
import CorpusIngestPanel from './CorpusIngestPanel';
import { maintenanceAPI } from '../../api/client';
import StatusChip from '../../components/StatusChip';
import ConfidenceBar from '../../components/ConfidenceBar';
import { describeLoadError } from '../../utils/loadError';
import { useAuth } from '../../context/AuthContext';
import { Button, PageHeader } from '../../components/ui';

const INITIAL_FORM = {
  tailNumber: '',
  date: '',
  partName: '',
  condition: '',
  location: '',
  jasc: '',
  discrepancy: '',
};

const QUICK_EXAMPLES = [
  {
    id: '813sk-door',
    label: '813SK · Door intercostal',
    form: {
      tailNumber: '813SK',
      date: '2025-11-16',
      partName: 'INTERCOSTAL',
      condition: 'CORRODED',
      location: 'PAX DOOR DD2',
      jasc: '5313',
      discrepancy: 'Found corrosion and delamination along lower web of PAX door surround intercostal during scheduled inspection.',
    },
  },
  {
    id: '508ae-seat',
    label: '508AE · Seat track',
    form: {
      tailNumber: '508AE',
      date: '2025-04-07',
      partName: 'SEAT TRACK',
      condition: 'CORRODED',
      location: 'CABIN FS 581',
      jasc: '5350',
      discrepancy: 'Cabin floor seat track corrosion found between FS 581 and FS 977; blend/rework exceeded limits, track replaced.',
    },
  },
  {
    id: '860nw-prox',
    label: '860NW · Door 2L prox sensor',
    form: {
      tailNumber: '860NW',
      date: '2025-06-15',
      partName: 'PROXIMITY SENSOR',
      condition: 'OUT OF RIG',
      location: 'DOOR 2L',
      jasc: '5210',
      discrepancy: 'DOOR 2L MID CABIN ECAM caution in flight; adjusted proximity switch 21MJ gap and replaced sensor.',
    },
  },
];

export default function MaintenanceIngest() {
  const { hasRole } = useAuth();
  const isAdmin = hasRole('admin');

  const [form, setForm] = useState(INITIAL_FORM);
  const [formSubmitting, setFormSubmitting] = useState(false);
  const [formResult, setFormResult] = useState(null);
  const [formError, setFormError] = useState(null);

  const canSubmit =
    form.tailNumber.trim() &&
    form.date.trim() &&
    form.partName.trim() &&
    form.discrepancy.trim();

  const handleSingleRecordSubmit = async (e) => {
    e.preventDefault();
    if (!canSubmit) {
      setFormError('Fill in Tail Number, Date, Part Name, and Discrepancy Text (cannot be blank).');
      return;
    }
    setFormSubmitting(true);
    setFormResult(null);
    setFormError(null);
    try {
      const payload = {
        tail_number: form.tailNumber.trim(),
        date: form.date,
        part_name: form.partName.trim(),
        condition: form.condition.trim(),
        location: form.location.trim(),
        jasc_code: form.jasc.trim(),
        discrepancy: form.discrepancy.trim(),
      };
      const { data } = await maintenanceAPI.submitRecord(payload);
      setFormResult(data);
    } catch (err) {
      setFormError(describeLoadError(err).message);
    } finally {
      setFormSubmitting(false);
    }
  };

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mx-auto max-w-4xl space-y-8">
        <PageHeader
          title="Maintenance Ingest"
          description="Import FAA SDR records or submit a single service record to the graph"
        />

        <p className="font-sans text-sm text-secondary">
          Have a pasted report or a .txt file instead?{' '}
          <Link to="/app/maintenance-ingest/extract" className="font-medium text-accent-ink dark:text-accent hover:underline">
            Extract the fields from free text →
          </Link>
        </p>

        {/* Panel 1: CSV upload */}
        <section className="halite-card halite-tint-sky p-6">
          <h2 className="font-brand text-lg text-primary">Upload CSV</h2>
          <p className="mb-4 mt-1 font-sans text-sm text-secondary">
            Import FAA SDR records from a CSV on your computer. Required columns: RegistryNNumber, DifficultyDate
            (MM/DD/YYYY), OperatorControlNumber.
          </p>
          <CsvUploader />
        </section>

        {/* Panel 2: Corpus Ingest (file already on the API server), admins only */}
        {isAdmin && <CorpusIngestPanel />}

        {/* Panel 3: Single Record Submission */}
        <section className="halite-card halite-tint-orange p-6">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-brand text-lg text-primary">Single Record Submission</h2>
              <p className="mt-1 font-sans text-sm text-secondary">
                Submit a new service record for immediate conflict resolution.
              </p>
            </div>
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-2 rounded-xl border border-theme bg-page/40 p-3">
            <span className="inline-flex items-center gap-1 text-xs font-medium text-primary">
              <SparklesIcon className="h-4 w-4 text-accent-ink dark:text-accent" aria-hidden="true" />
              Fill real FAA example:
            </span>
            {QUICK_EXAMPLES.map((ex) => (
              <button
                key={ex.id}
                type="button"
                onClick={() => {
                  setForm(ex.form);
                  setFormError(null);
                  setFormResult(null);
                }}
                className="rounded-md border border-theme bg-surface px-2.5 py-1 text-xs font-medium text-primary transition hover:border-accent hover:text-accent-ink dark:hover:text-accent"
              >
                {ex.label}
              </button>
            ))}
          </div>

          <form onSubmit={handleSingleRecordSubmit} className="mt-5 space-y-5">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="form-tail" className="halite-label">Tail Number</label>
                <input id="form-tail" required className="halite-input" value={form.tailNumber} onChange={e => setForm({...form, tailNumber: e.target.value})} placeholder="e.g. 508AE" />
              </div>
              <div>
                <label htmlFor="form-date" className="halite-label">Date</label>
                <input id="form-date" required type="date" className="halite-input" value={form.date} onChange={e => setForm({...form, date: e.target.value})} />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <div>
                <label htmlFor="form-part" className="halite-label">Part Name</label>
                <input id="form-part" required className="halite-input" value={form.partName} onChange={e => setForm({...form, partName: e.target.value})} placeholder="e.g. PROXIMITY SENSOR" />
              </div>
              <div>
                <label htmlFor="form-condition" className="halite-label">Condition</label>
                <input id="form-condition" className="halite-input" value={form.condition} onChange={e => setForm({...form, condition: e.target.value})} placeholder="e.g. INOPERATIVE" />
              </div>
              <div>
                <label htmlFor="form-location" className="halite-label">Location</label>
                <input id="form-location" className="halite-input" value={form.location} onChange={e => setForm({...form, location: e.target.value})} placeholder="e.g. ZONE 200" />
              </div>
            </div>

            <div className="sm:max-w-xs">
              <label htmlFor="form-jasc" className="halite-label">JASC Code</label>
              <input id="form-jasc" className="halite-input font-mono" value={form.jasc} onChange={e => setForm({...form, jasc: e.target.value})} placeholder="e.g. 3230" />
            </div>

            <div>
              <label htmlFor="form-text" className="halite-label">Discrepancy Text</label>
              <textarea id="form-text" required rows={3} className="halite-input" value={form.discrepancy} onChange={e => setForm({...form, discrepancy: e.target.value})} placeholder="Describe the reported discrepancy and corrective action…"></textarea>
            </div>

            <div className="flex flex-wrap gap-3">
              <Button type="submit" loading={formSubmitting}>
                {formSubmitting ? 'Processing...' : 'Submit Record'}
              </Button>
              <Button
                variant="ghost"
                onClick={() => {
                  setForm(INITIAL_FORM);
                  setFormResult(null);
                  setFormError(null);
                }}
                disabled={formSubmitting}
              >
                Reset
              </Button>
            </div>
          </form>

          {formError && (
            <p role="alert" className="mt-4 rounded-md bg-red-500/10 px-3 py-2 font-sans text-sm text-red-700 dark:text-red-400">
              {formError}
            </p>
          )}

          {formResult && (
            <div className="mt-6 rounded-xl border border-theme bg-black/5 p-4 dark:bg-white/5">
              <div className="mb-4 flex flex-wrap items-start justify-between gap-4">
                <div>
                  <h3 className="font-brand text-primary mb-1">Classification Result</h3>
                  <div className="flex items-center gap-3">
                    <StatusChip status={formResult.status_applied || formResult.route} />
                    <span className="border-l border-theme pl-3 font-sans text-sm text-secondary">
                      Routed to: <strong className="text-primary">{String(formResult.route || '').replaceAll('_', ' ')}</strong>
                    </span>
                  </div>
                </div>
                <ConfidenceBar
                  confidence={formResult.confidence}
                  classification={formResult.classification?.label}
                  candidateCount={formResult.candidates_considered}
                  status={formResult.status_applied}
                />
              </div>

              <div className="mb-4 rounded bg-black/10 p-3 font-sans text-sm text-primary dark:bg-white/10">
                <strong className="mb-1 block text-secondary">Rationale:</strong>
                {formResult.classification?.rationale || 'N/A'}
              </div>

              {formResult.route === 'needs_review' && (
                <Link to="/app/integrity/review" className="inline-flex items-center gap-2 font-sans text-sm font-medium text-accent-ink dark:text-accent hover:underline">
                  View in Review Queue →
                </Link>
              )}
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
