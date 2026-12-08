import { captionFor, count } from './format';

const ITEMS = [
  ['linked_by_citation', 'Linked by citation', 'halite-tint-violet'],
  ['linked_automatically', 'Linked automatically', 'halite-tint-sky'],
  ['decided_by_reviewer', 'Decided by reviewers', 'halite-tint-emerald'],
  ['total_corrected', 'Records corrected by a newer record', 'halite-tint-orange'],
];

export default function CorrectionCounters({ data }) {
  const corrections = data.corrections || {};
  return (
    <section aria-label="Corrections" className="space-y-2">
      <h2 className="font-brand text-lg text-primary">Corrections</h2>
      <p className="text-sm text-secondary">{captionFor(data)}</p>
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {ITEMS.map(([key, label, tint]) => (
          <li key={key} className={`halite-card ${tint} p-4`}>
            <p className="text-sm text-secondary">{label}</p>
            <p className="mt-1 font-brand text-3xl text-primary">{count(corrections[key])}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
