import { useEffect, useState } from 'react';
import { Button } from '../../../components/ui';
import ResearchChart from '../../../components/ui/ResearchChart';
import { dataNote, decimal, stageFor, UNKNOWN_COUNT, withInterval } from './format';

const pointsOf = (block) => (block?.reliability || [])
  .filter((bin) => bin.n > 0 && typeof bin.mean_p === 'number' && typeof bin.observed_rate === 'number')
  .map((bin) => ({ x: bin.mean_p, y: bin.observed_rate, label: `${decimal(bin.bin_low)} to ${decimal(bin.bin_high)}, ${bin.n} pairs` }));

const DIAGONAL = [{ x: 0, y: 0, label: 'Perfect calibration' }, { x: 1, y: 1, label: 'Perfect calibration' }];
const TOP_LABEL = 'pairs staging would score (top candidate)';

function Metrics({ name, block, tint }) {
  return (
    <div className={`halite-card ${tint} p-4`}>
      <h3 className="font-brand text-base text-primary">{name}</h3>
      <dl className="mt-2 space-y-1 text-sm text-primary">
        <div><dt className="inline text-secondary">ECE </dt><dd className="inline font-mono">{withInterval(block?.ece)}</dd></div>
        <div><dt className="inline text-secondary">Brier </dt><dd className="inline font-mono">{withInterval(block?.brier)}</dd></div>
      </dl>
    </div>
  );
}

export default function ReliabilitySection({ calibration }) {
  const staging = calibration.as_staging_scores_them || null;
  const [view, setView] = useState(staging ? 'top' : 'all');

  useEffect(() => {
    setView(staging ? 'top' : 'all');
  }, [calibration, staging]);

  const showTop = Boolean(staging) && view === 'top';
  const block = showTop ? staging : calibration;
  const n = block.n ?? calibration.n;
  const series = [
    { id: 'fitted', label: 'Fitted confidence', role: 'ours', points: pointsOf(block.fitted) },
    { id: 'handweighted', label: 'Hand-weighted score', role: 'baseline', points: pointsOf(block.handweighted) },
    { id: 'diagonal', label: 'Perfect calibration', role: 'control', points: DIAGONAL },
  ];
  const scope = showTop ? TOP_LABEL : 'all candidate pairs';
  return (
    <section className="space-y-4" aria-label="Reliability">
      {staging && (
        <div className="flex flex-wrap gap-2" role="group" aria-label="Pairs shown">
          <Button variant={showTop ? 'primary' : 'outline'} aria-pressed={showTop} onClick={() => setView('top')}>Top candidate</Button>
          <Button variant={showTop ? 'outline' : 'primary'} aria-pressed={!showTop} onClick={() => setView('all')}>All pairs</Button>
        </div>
      )}
      <ResearchChart
        title={showTop ? `Reliability: ${TOP_LABEL}` : 'Reliability: all candidate pairs'}
        year={calibration.year}
        stage={stageFor(calibration)}
        n={n}
        originals={block.fitted?.n_reports ?? UNKNOWN_COUNT}
        resamples={block.fitted?.resamples ?? UNKNOWN_COUNT}
        xLabel="Mean predicted"
        yLabel="Observed rate"
        series={series}
        caption={`${scope}; ${dataNote(calibration)}. The fitted confidence is compared with the hand-weighted score, which is a score, not a probability. Bins with no pairs are left out.`}
      />
      <div className="grid gap-4 sm:grid-cols-2">
        <Metrics name="Fitted confidence" block={block.fitted} tint="halite-tint-sky" />
        <Metrics name="Hand-weighted score" block={block.handweighted} tint="halite-tint-orange" />
      </div>
    </section>
  );
}
