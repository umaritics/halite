import { memo, useEffect, useRef, useState } from 'react';
import { Badge } from '../../components/ui';
import SourceNarrative from './SourceNarrative';

export const TurnDeltaStrip = memo(TurnDeltaStripImpl);
function TurnDeltaStripImpl({ currentTurn, previousTurn }) {
  const delta = currentTurn?.response?.ranking_delta;
  const movedUp = delta?.moved_up || [];
  const movedDown = delta?.moved_down || [];
  const newParts = delta?.new || [];
  const currEntropy = currentTurn?.response?.beliefs?.entropy;
  const prevEntropy = previousTurn?.response?.beliefs?.entropy;
  const entropyDiff =
    Number.isFinite(currEntropy) && Number.isFinite(prevEntropy) ? currEntropy - prevEntropy : null;

  const hasDelta =
    movedUp.length > 0 ||
    movedDown.length > 0 ||
    newParts.length > 0 ||
    (entropyDiff !== null && Math.abs(entropyDiff) >= 0.01);

  if (!hasDelta) return null;

  return (
    <section
      aria-label="Live ranking changes"
      className="halite-card border-accent/35 bg-accent/5 px-4 py-3 text-xs"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="eyebrow">Turn-over-turn shift</span>
        {entropyDiff !== null && Math.abs(entropyDiff) >= 0.01 && (
          <span
            className={`font-mono ${
              entropyDiff < 0
                ? 'text-emerald-700 dark:text-emerald-400'
                : 'text-amber-700 dark:text-amber-400'
            }`}
          >
            Entropy {entropyDiff < 0 ? '' : '+'}
            {entropyDiff.toFixed(2)} bits
          </span>
        )}
      </div>
      <div className="mt-2 flex flex-wrap gap-1.5">
        {movedUp.slice(0, 4).map((item) => {
          const name = typeof item === 'string' ? item : item?.part_name;
          return name ? (
            <Badge key={`up:${name}`} tone="success">
              ▲ {name}
            </Badge>
          ) : null;
        })}
        {newParts.slice(0, 3).map((item) => {
          const name = typeof item === 'string' ? item : item?.part_name;
          return name ? (
            <Badge key={`new:${name}`} tone="accent">
              NEW {name}
            </Badge>
          ) : null;
        })}
        {movedDown.slice(0, 3).map((item) => {
          const name = typeof item === 'string' ? item : item?.part_name;
          return name ? (
            <Badge key={`dn:${name}`} tone="warning">
              ▼ {name}
            </Badge>
          ) : null;
        })}
      </div>
    </section>
  );
}

function SavedEvidencePanelImpl({ response, highlighted, onHighlight, sourceSelection }) {
  const [view, setView] = useState('all');
  const evidenceRefs = useRef({});
  const checks = response?.ranked_checks || [];
  const evidence = response?.evidence || [];
  const topScore = Math.max(...checks.map((c) => Number(c.score) || 0), 0.0001);

  useEffect(() => {
    if (!highlighted) return;
    if (view === 'ranking') setView('all');
    const node = evidenceRefs.current[highlighted];
    if (node && typeof node.scrollIntoView === 'function') {
      node.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    }
  }, [highlighted, view]);

  return (
    <div className="space-y-4">
      <div
        className="flex items-center gap-1 rounded-xl border border-theme bg-surface p-1 text-xs"
        role="group"
        aria-label="Inspector view"
      >
        {[
          { id: 'all', label: 'All' },
          { id: 'ranking', label: `Ranking (${checks.length})` },
          { id: 'evidence', label: `Evidence (${evidence.length})` },
        ].map((tab) => (
          <button
            key={tab.id}
            type="button"
            aria-pressed={view === tab.id}
            onClick={() => setView(tab.id)}
            className={`flex-1 rounded-lg px-2.5 py-1.5 font-medium transition ${
              view === tab.id
                ? 'bg-accent text-white dark:text-black'
                : 'text-secondary hover:text-primary'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {view !== 'evidence' && (
        <section className="halite-card p-4 sm:p-5" aria-label="Historical ranking">
          <div className="flex items-baseline justify-between gap-2">
            <h2 className="font-brand text-base text-primary">Historical ranking</h2>
            <span className="font-mono text-xs text-secondary">{checks.length} parts</span>
          </div>
          <p className="mt-1 text-[11px] text-secondary">
            Rank scores describe the retrieved history. They do not establish a fault cause.
          </p>
          {!checks.length && <p className="mt-3 text-sm text-secondary">No ranked checks were found.</p>}
          <ol
            className={`mt-3 space-y-2.5 pr-1 ${
              view === 'all' ? 'max-h-[17rem] overflow-y-auto' : ''
            }`}
          >
            {checks.map((check) => {
              const pct = Math.max(4, Math.min(100, ((Number(check.score) || 0) / topScore) * 100));
              return (
                <li
                  key={check.part_name}
                  className="min-w-0 rounded-xl border border-theme/70 bg-page/30 p-3 text-xs"
                >
                  <div className="flex items-baseline justify-between gap-2 text-primary">
                    <strong className="truncate font-medium">
                      {check.rank}. {check.part_name}
                    </strong>
                    <span className="shrink-0 font-mono text-[11px] text-secondary">
                      Score {typeof check.score === 'number' ? check.score.toFixed(3) : check.score}
                    </span>
                  </div>
                  <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-page" aria-hidden="true">
                    <div
                      className="h-full rounded-full bg-accent/80 transition-[width] duration-500 ease-out"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <p className="mt-1.5 text-[11px] text-secondary">
                    {check.evidence_count} records · {(check.sources || []).join(', ')}
                  </p>
                  {(check.evidence_record_ids || []).length > 0 && (
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {(check.evidence_record_ids || []).slice(0, 5).map((id) => (
                        <button
                          type="button"
                          key={id}
                          className={`rounded border px-1.5 py-0.5 font-mono text-[10px] transition break-all ${
                            highlighted === id
                              ? 'border-accent bg-accent text-black'
                              : 'border-theme text-accent hover:border-accent'
                          }`}
                          onClick={() => onHighlight(id)}
                        >
                          {id}
                        </button>
                      ))}
                      {check.evidence_record_ids.length > 5 && (
                        <span className="px-1 py-0.5 text-[10px] text-secondary">
                          +{check.evidence_record_ids.length - 5} more
                        </span>
                      )}
                    </div>
                  )}
                </li>
              );
            })}
          </ol>
        </section>
      )}

      {view !== 'ranking' && (
        <section className="halite-card p-4 sm:p-5" aria-label="Saved evidence">
          <div className="flex items-baseline justify-between gap-2">
            <h2 className="font-brand text-base text-primary">Saved evidence</h2>
            <span className="font-mono text-xs text-secondary">{evidence.length} records</span>
          </div>
          <p className="mt-1 text-[11px] text-secondary">Original record text saved with this turn.</p>
          {highlighted && !evidence.some((record) => record.record_id === highlighted) && (
            <p
              role="status"
              className="mt-2 rounded-lg border border-amber-500/30 bg-amber-500/5 p-2.5 text-xs text-secondary"
            >
              {highlighted} is referenced by the ranking but its narrative is absent from this turn’s saved evidence.
            </p>
          )}
          {!evidence.length && (
            <p className="mt-3 text-sm text-secondary">No records were retrieved for this turn.</p>
          )}
          <div
            className={`mt-3 space-y-2 pr-1 ${
              view === 'all' ? 'max-h-[21rem] overflow-y-auto' : ''
            }`}
          >
            {evidence.map((record) => (
              <details
                key={record.record_id}
                ref={(node) => {
                  if (node) evidenceRefs.current[record.record_id] = node;
                }}
                open={highlighted === record.record_id || undefined}
                className={`min-w-0 rounded-xl border p-3 transition ${
                  highlighted === record.record_id ? 'border-accent bg-accent/5' : 'border-theme'
                }`}
              >
                <summary className="cursor-pointer break-all text-xs font-medium text-accent">
                  <span className="font-mono">{record.record_id}</span> · {record.part_name || 'Unnamed part'}
                </summary>
                <div className="mt-2 flex flex-wrap items-center gap-2 text-[11px] text-secondary">
                  {record.asset_id && <span>Aircraft identifier: {record.asset_id} · </span>}
                  <span>{record.occurred_at}</span>
                  {record.is_superseded && (
                    <Badge tone="warning">Superseded — historical context only</Badge>
                  )}
                </div>
                <SourceNarrative
                  text={
                    response.grounding?.evidence?.find((source) => source.record_id === record.record_id)
                      ?.text ?? record.text
                  }
                  annotation={
                    sourceSelection?.recordId === record.record_id
                      ? sourceSelection.sentence.candidates?.find(
                          (candidate) => candidate.record_id === record.record_id,
                        )?.source_matches
                      : undefined
                  }
                  selected={sourceSelection?.recordId === record.record_id}
                />
              </details>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

const SavedEvidencePanel = memo(SavedEvidencePanelImpl);
export default SavedEvidencePanel;
