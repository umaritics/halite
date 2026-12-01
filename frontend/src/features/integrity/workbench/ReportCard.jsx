import { labelText } from '../../../lib/reviewLabels';

const FIELDS = [
  ['part_name', 'Part'],
  ['jasc_code', 'JASC code'],
  ['part_location', 'Location'],
  ['part_condition', 'Condition'],
];

const SCORE_KINDS = {
  calibrated: 'fitted confidence',
  handweighted: 'hand-weighted score',
};

export function scoreText(item) {
  if (typeof item.score !== 'number') return 'No score stored';
  const kind = SCORE_KINDS[item.score_kind] || 'score';
  return `${kind} ${item.score.toFixed(2)}`;
}

const show = (value) => (value === null || value === undefined || value === '' ? 'none' : String(value));

// One maintenance report. Fields in `changed` are highlighted; with `against` the new value is
// shown as "prior value → new value".
export function ReportCard({ title, report, changed = [], against = null, testId }) {
  return (
    <section className="halite-card p-4" aria-label={title} data-testid={testId}>
      <span className="eyebrow mb-3 block">{title}</span>
      <p className="mb-3 font-mono text-xs text-secondary">
        {report.tail_number} · {report.record_id} · {report.occurred_at || report.submitted_at || 'no date'}
      </p>
      <dl className="space-y-2 text-sm">
        {FIELDS.map(([key, label]) => {
          const isChanged = changed.includes(key);
          return (
            <div
              key={key}
              data-changed={isChanged ? 'true' : 'false'}
              className={isChanged ? 'rounded border border-amber-600/40 bg-amber-500/10 px-2 py-1' : 'px-2 py-1'}
            >
              <dt className="text-xs text-secondary">{label}</dt>
              <dd className="text-primary">
                {isChanged && against
                  ? `${show(against[key])} → ${show(report[key])}`
                  : show(report[key])}
              </dd>
            </div>
          );
        })}
      </dl>
      {report.text && <p className="mt-3 whitespace-pre-wrap text-sm text-primary">{report.text}</p>}
    </section>
  );
}

export function Assessment({ item }) {
  return (
    <section className="halite-card p-4" aria-label="Assessment">
      <span className="eyebrow mb-3 block">ASSESSMENT</span>
      <dl className="grid grid-cols-2 gap-2 text-sm">
        <div><dt className="text-xs text-secondary">Score</dt><dd className="text-primary">{scoreText(item)}</dd></div>
        <div><dt className="text-xs text-secondary">Label</dt><dd className="text-primary">{item.label ? labelText(item.label) : 'none'}</dd></div>
        <div><dt className="text-xs text-secondary">Method</dt><dd className="text-primary">{item.method || 'none'}</dd></div>
        <div><dt className="text-xs text-secondary">Model version</dt><dd className="text-primary">{item.model_version || 'none'}</dd></div>
      </dl>
      <p className="mt-3 text-sm text-primary">{item.rationale || 'No rationale stored.'}</p>
    </section>
  );
}
