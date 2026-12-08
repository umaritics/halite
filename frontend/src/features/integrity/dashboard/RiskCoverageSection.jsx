import { useEffect, useMemo, useState } from 'react';
import { Badge, Button, EmptyState } from '../../../components/ui';
import ResearchChart from '../../../components/ui/ResearchChart';
import { count, dataNote, percentage, stageFor, statByLabel, UNKNOWN_COUNT, withInterval } from './format';

const finite = (value) => typeof value === 'number' && Number.isFinite(value);
const fmtThreshold = (v) => (finite(v) ? Number(v.toFixed(4)) : v);

function nearestIndex(curve, target) {
  if (!finite(target)) return 0;
  let best = 0;
  curve.forEach((row, index) => {
    if (Math.abs(row.t_high - target) < Math.abs(curve[best].t_high - target)) best = index;
  });
  return best;
}

const Fact = ({ label, value }) => (
  <div className="halite-card p-3">
    <dt className="text-xs text-secondary">{label}</dt>
    <dd className="mt-1 font-brand text-lg text-primary">{value}</dd>
  </div>
);

function Proposal({ name, value, isProposal }) {
  if (!finite(value)) return null;
  return <li>{name} {value} {isProposal && <Badge tone="warning">proposal</Badge>}</li>;
}

export default function RiskCoverageSection({ calibration, summary }) {
  const policy = calibration.policy;
  const curve = useMemo(() => (policy?.curve || []).filter((row) => finite(row.t_high)), [policy]);
  const [index, setIndex] = useState(() => nearestIndex(curve, policy?.t_high));

  useEffect(() => {
    setIndex(nearestIndex(curve, policy?.t_high));
  }, [curve, policy?.t_high]);

  if (!policy || curve.length === 0) {
    return (
      <EmptyState
        title="Risk and coverage"
        body="No policy has been computed for this calibration yet. Run python -m integrity.policy (backend/integrity/bench/README.md, section 6) to write it."
      />
    );
  }
  const safeIndex = Math.min(index, curve.length - 1);
  const row = curve[safeIndex];
  const plotted = curve.filter((r) => finite(r.coverage) && finite(r.wrong_link_share));
  const peak = Math.max(0, ...plotted.map((r) => r.wrong_link_share));
  const yMax = peak > 0 ? Math.min(1, Math.ceil(peak * 20) / 20) : 1;
  const chosen = policy.coverage?.value != null && policy.wrong_link_share?.value != null
    ? [{ x: policy.coverage.value, y: policy.wrong_link_share.value, label: `Chosen t_high ${policy.t_high}`, xCI: policy.coverage, yCI: policy.wrong_link_share }]
    : [];
  const selected = finite(row.coverage) && finite(row.wrong_link_share)
    ? [{ x: row.coverage, y: row.wrong_link_share, label: `Selected t_high ${fmtThreshold(row.t_high)}` }] : [];
  const series = [
    { id: 'curve', label: 'Risk-coverage curve', role: 'ours', points: plotted.map((r) => ({ x: r.coverage, y: r.wrong_link_share, label: `t_high ${fmtThreshold(r.t_high)}` })) },
    { id: 'chosen', label: 'Chosen t_high', role: 'accepted', line: false, points: chosen },
    { id: 'selected', label: 'Slider position', role: 'control', line: false, points: selected },
  ];
  const awaiting = statByLabel(summary, 'Awaiting review');
  const year = calibration.year;

  const chosenIdx = nearestIndex(curve, policy.t_high);
  const presets = [
    { label: 'Safety-first (high threshold)', idx: curve.length - 1 },
    { label: 'Chosen operating point', idx: chosenIdx },
    { label: 'Max automation (low threshold)', idx: Math.min(curve.length - 1, Math.max(0, chosenIdx - Math.max(1, Math.floor(chosenIdx / 2)))) },
  ];

  return (
    <section className="space-y-4" aria-label="Risk and coverage">
      <ResearchChart
        title="Risk and coverage"
        year={year}
        stage={stageFor(calibration)}
        n={policy.n}
        originals={calibration.fitted?.n_reports ?? UNKNOWN_COUNT}
        resamples={calibration.fitted?.resamples ?? UNKNOWN_COUNT}
        xLabel="Coverage"
        yLabel="Wrong-link share"
        yDomain={[0, yMax]}
        series={series}
        caption={`Each point is one automatic-accept threshold (t_high), all candidate pairs; ${dataNote(calibration)}. Wrong-link share is the share of automatically accepted pairs that were wrong.`}
      />
      <div className="halite-card halite-tint-orange space-y-3 p-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <label className="text-sm font-medium text-primary" htmlFor="t-high-slider">
            Automatic-accept threshold (t_high): {fmtThreshold(row.t_high)}
          </label>
          <div className="flex flex-wrap gap-1.5">
            {presets.map((p) => (
              <Button
                key={p.label}
                size="sm"
                variant={safeIndex === p.idx ? 'primary' : 'outline'}
                onClick={() => setIndex(p.idx)}
              >
                {p.label}
              </Button>
            ))}
          </div>
        </div>
        <input
          id="t-high-slider"
          type="range"
          className="w-full"
          min={0}
          max={curve.length - 1}
          step={1}
          value={safeIndex}
          onChange={(event) => setIndex(Number(event.target.value))}
          aria-valuetext={`t_high ${fmtThreshold(row.t_high)}`}
        />
        {row.below_t_low && <p className="text-xs text-secondary">This threshold is at or below t_low, so the same pairs would be accepted and dismissed.</p>}
        <p className="text-sm text-secondary">On the {year} benchmark pairs (n={count(policy.n)}) at this threshold:</p>
        <dl className="grid gap-3 sm:grid-cols-3" aria-label="Outcomes at the selected threshold">
          <Fact label="Auto accepted" value={count(row.auto_accepted)} />
          <Fact label="Needs review" value={count(row.needs_review)} />
          <Fact label="No action" value={count(row.no_action)} />
          <Fact label="Coverage" value={percentage(row.coverage)} />
          <Fact label="Wrong-link share" value={percentage(row.wrong_link_share)} />
          <Fact label="Wrong-link upper bound (95%)" value={percentage(row.wrong_link_upper)} />
        </dl>
        <ul className="flex flex-wrap gap-x-6 gap-y-1 text-sm text-primary" aria-label="Policy settings">
          <Proposal name="alpha" value={policy.alpha} isProposal={policy.alpha_is_proposal} />
          <Proposal name="beta" value={policy.beta} isProposal={policy.beta_is_proposal} />
          {finite(policy.t_high) && <li>chosen t_high {fmtThreshold(policy.t_high)}</li>}
          {finite(policy.t_low) && <li>chosen t_low {fmtThreshold(policy.t_low)}</li>}
          {policy.operating_point && <li>operating point {policy.operating_point}</li>}
        </ul>
        {(policy.notes || []).length > 0 && (
          <ul className="list-disc space-y-1 pl-5 text-xs text-secondary" aria-label="Policy notes">
            {policy.notes.map((note) => <li key={note}>{note}</li>)}
          </ul>
        )}
        {policy.coverage && <p className="text-xs text-secondary">At the chosen threshold, coverage {withInterval(policy.coverage, percentage)}; wrong-link share {withInterval(policy.wrong_link_share, percentage)}.</p>}
      </div>
      <div className="grid gap-4 sm:grid-cols-2" aria-label="Queue before and after">
        <div className="halite-card halite-tint-sky p-4">
          <h3 className="font-brand text-base text-primary">Live queue now</h3>
          <p className="mt-1 text-2xl text-primary">{awaiting ? count(awaiting.value) : 'Undefined'}</p>
          <p className="text-xs text-secondary">{awaiting?.label || 'Awaiting review'}, from the record graph</p>
        </div>
        <div className="halite-card halite-tint-emerald p-4">
          <h3 className="font-brand text-base text-primary">Sent to review at this threshold</h3>
          <p className="mt-1 text-2xl text-primary">{count(row.needs_review)}</p>
          <p className="text-xs text-secondary">On the {year} benchmark pairs, not a forecast for the live queue</p>
        </div>
      </div>
    </section>
  );
}
