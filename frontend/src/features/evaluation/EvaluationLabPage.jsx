import { useCallback, useEffect, useId, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { SparklesIcon } from '@heroicons/react/24/outline';
import { Bar, BarChart, CartesianGrid, Cell, ErrorBar, Tooltip, XAxis, YAxis } from 'recharts';
import { Badge, Button, Card, EmptyState, ErrorCard, PageHeader, Pagination, Skeleton } from '../../components/ui';
import { RESEARCH_COLOURS, percentage } from '../../components/ui/ResearchChart';
import { formatDate } from '../../utils/format';
import { describeLoadError } from '../../utils/loadError';
import { evaluationAPI } from './api';

const ARTIFACTS_PAGE_SIZE = 12;

const METRICS = [
  { id: 'top1_accuracy', label: 'Top-1 accuracy' },
  { id: 'top3_accuracy', label: 'Top-3 accuracy' },
  { id: 'top5_accuracy', label: 'Top-5 accuracy' },
];

const REPLAY_SHOWCASE_PRESETS = [
  { id: 'AALA202502109524', label: 'WIRE → LIGHT' },
  { id: 'AALA202501130507', label: 'HYD SYS → OIL FILTER' },
  { id: 'AALA202502044551', label: 'LANDING GEAR → BYPASS VALVE' },
  { id: 'AALA202501160287', label: 'INDICATOR → TRANSMITTER' },
  { id: 'AALA202501299860', label: 'FUEL SYS → CHECK VALVE' },
];

function shortMethodLabel(run) {
  const key = (run.method_key || run.ranker || '').toLowerCase();
  if (key === 'b5_triple') return 'B5 (B2+B3+B4)';
  if (key === 'b7_lite') return 'B7-lite';
  if (key === 'b7_full') return 'B7 (v2)';
  return key.toUpperCase() || 'Run';
}

function formatCI(ci) {
  if (!Array.isArray(ci) || ci.length !== 2) return '—';
  return `${percentage(ci[0])} to ${percentage(ci[1])}`;
}

function MethodComparisonChart({ runs, splitLabel, splitYear, metric }) {
  const headingId = useId();
  const metricLabel = METRICS.find((m) => m.id === metric)?.label || metric;

  const { rows, winnerKey, nPairs } = useMemo(() => {
    const valid = (runs || []).filter((r) => typeof r?.[metric] === 'number');
    const maxVal = valid.reduce((best, r) => Math.max(best, r[metric]), -1);
    const bestRun = valid.find((r) => r[metric] === maxVal);
    const bestKey = bestRun ? bestRun.method_key || bestRun.ranker : null;
    const mapped = valid.map((r) => {
      const val = r[metric];
      const ci = metric === 'top1_accuracy' && Array.isArray(r.top1_ci_95) ? r.top1_ci_95 : null;
      const errorY = ci ? [Math.max(0, val - ci[0]), Math.max(0, ci[1] - val)] : null;
      const key = r.method_key || r.ranker;
      return {
        ...r,
        key,
        shortLabel: shortMethodLabel(r),
        value: val,
        ci,
        errorY,
        isWinner: key === bestKey,
      };
    });
    return {
      rows: mapped,
      winnerKey: bestKey,
      nPairs: valid[0]?.pairs_evaluated ?? null,
    };
  }, [runs, metric]);

  if (!rows.length) {
    return (
      <EmptyState
        title="No Suite B runs for this split"
        body="No committed retrieval benchmark runs were found for the selected split."
      />
    );
  }

  const peak = Math.max(0.1, ...rows.map((r) => (r.ci ? r.ci[1] : r.value)));
  const yMax = Math.min(1, Math.ceil(peak * 10) / 10);

  return (
    <figure className="halite-card halite-tint-sky min-w-0 p-4 sm:p-6" aria-labelledby={headingId}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 id={headingId} className="font-brand text-lg text-primary">
            Suite B resolution prediction · {metricLabel}
          </h2>
          <p className="mt-1 text-sm text-secondary">
            {splitYear ? `${splitYear} ` : ''}
            {splitLabel}
            {nPairs != null ? ` · n=${nPairs} correction pairs` : ''}
            {metric === 'top1_accuracy' ? ' · 95% bootstrap intervals' : ''}
          </p>
        </div>
        {winnerKey && (
          <Badge tone="accent">
            Top method: {shortMethodLabel({ method_key: winnerKey })}
          </Badge>
        )}
      </div>

      <div className="mt-4 min-w-0" aria-hidden="true">
        <BarChart
          responsive
          data={rows}
          style={{ width: '100%', height: 320 }}
          margin={{ top: 16, right: 24, bottom: 24, left: 8 }}
        >
          <CartesianGrid stroke="currentColor" className="text-secondary" opacity={0.18} />
          <XAxis dataKey="shortLabel" tick={{ fill: 'currentColor', fontSize: 12 }} />
          <YAxis
            domain={[0, yMax]}
            tickFormatter={percentage}
            tick={{ fill: 'currentColor', fontSize: 12 }}
            width={56}
          />
          <Tooltip
            content={({ active, payload }) => {
              const row = payload?.[0]?.payload;
              if (!active || !row) return null;
              return (
                <div className="halite-card p-3 text-xs text-primary">
                  <p className="font-semibold">{row.label || row.shortLabel}</p>
                  <p>
                    {metricLabel}: {percentage(row.value)}
                  </p>
                  {row.ci && <p>95% CI: {formatCI(row.ci)}</p>}
                  <p className="text-secondary">
                    n={row.pairs_evaluated} · {row.source_file}
                  </p>
                </div>
              );
            }}
          />
          <Bar dataKey="value" isAnimationActive={false} radius={[4, 4, 0, 0]}>
            {rows.map((row) => (
              <Cell
                key={row.key}
                fill={row.isWinner ? RESEARCH_COLOURS.ours : RESEARCH_COLOURS.baseline}
              />
            ))}
            {metric === 'top1_accuracy' && (
              <ErrorBar
                dataKey="errorY"
                direction="y"
                width={4}
                strokeWidth={1.5}
                stroke="currentColor"
                isAnimationActive={false}
              />
            )}
          </Bar>
        </BarChart>
      </div>

      <ul className="mt-2 flex flex-wrap gap-4 text-sm text-primary" aria-label="Chart legend">
        <li className="flex items-center gap-2">
          <span
            aria-hidden="true"
            className="h-3 w-3 rounded-full"
            style={{ backgroundColor: RESEARCH_COLOURS.ours }}
          />
          Highest in split
        </li>
        <li className="flex items-center gap-2">
          <span
            aria-hidden="true"
            className="h-3 w-3 rounded-full"
            style={{ backgroundColor: RESEARCH_COLOURS.baseline }}
          />
          Other compared methods
        </li>
      </ul>

      <figcaption className="mt-3 text-sm text-secondary">
        Each bar reports exact committed Suite B accuracy for {splitYear || splitLabel}.{' '}
        {metric === 'top1_accuracy'
          ? 'Whiskers show 95% bootstrap confidence intervals.'
          : '95% bootstrap intervals are committed for Top-1 accuracy (see table below).'}
      </figcaption>
    </figure>
  );
}

function LiveSmokeSection({ liveSmoke }) {
  const mh = liveSmoke?.modes?.mid_heuristic;
  const v2 = liveSmoke?.modes?.hybrid_v2;
  if (!mh && !v2) return null;

  return (
    <Card
      title="Live 2,085-record corpus smoke · Mid heuristic vs Retrieval v2"
      className="halite-tint-emerald"
      actions={
        <Badge tone="success">
          n={liveSmoke?.n_queries || v2?.n_queries || 40} random fleet queries
        </Badge>
      }
    >
      <div className="grid gap-4 md:grid-cols-2">
        {mh && (
          <div className="rounded-xl border border-theme bg-page/40 p-4 space-y-2">
            <div className="flex items-center justify-between gap-2">
              <h3 className="font-brand text-sm text-primary">Mid heuristic (B1)</h3>
              <Badge tone="warning">Baseline</Badge>
            </div>
            <p className="font-mono text-xs text-primary">
              Empty hypotheses: <span className="font-semibold text-amber-700 dark:text-amber-400">{mh.empty_hypotheses_count}/{mh.n_queries} ({(mh.empty_hypotheses_rate * 100).toFixed(1)}%)</span>
            </p>
            <p className="font-mono text-xs text-secondary">
              Mean parts/query: {mh.mean_hypotheses} · p50 {mh.p50_ms} ms · p95 {mh.p95_ms} ms
            </p>
          </div>
        )}
        {v2 && (
          <div className="rounded-xl border border-emerald-500/40 bg-emerald-50/70 p-4 space-y-2 dark:bg-emerald-500/5">
            <div className="flex items-center justify-between gap-2">
              <h3 className="font-brand text-sm text-primary">Hybrid v2 (B7)</h3>
              <Badge tone="success">0% empty</Badge>
            </div>
            <p className="font-mono text-xs text-primary">
              Empty hypotheses: <span className="font-semibold text-emerald-700 dark:text-emerald-400">{v2.empty_hypotheses_count}/{v2.n_queries} ({(v2.empty_hypotheses_rate * 100).toFixed(1)}%)</span>
            </p>
            <p className="font-mono text-xs text-secondary">
              Mean parts/query: {v2.mean_hypotheses} · p50 {v2.p50_ms} ms · p95 {v2.p95_ms} ms
            </p>
          </div>
        )}
      </div>
    </Card>
  );
}

function RQ3Section({ rq3 }) {
  const active = rq3?.test || rq3?.tune;
  if (!active) return null;
  const blocks = [
    { title: '2025 held-out test', data: rq3?.test },
    { title: '2024 tune split', data: rq3?.tune },
  ].filter((b) => b.data);

  return (
    <Card
      title="RQ3 · Correction-aware demotion (SUPERSEDES awareness)"
      className="halite-tint-violet"
      actions={
        <span className="text-xs text-secondary">
          λ = {active.lambda_aware} on superseded originals
        </span>
      }
    >
      <div className="grid gap-4 md:grid-cols-2">
        {blocks.map(({ title, data }) => (
          <div key={title} className="rounded-lg border border-theme bg-page/30 p-4 space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h3 className="font-brand text-base text-primary">{title}</h3>
              <span className="text-xs text-secondary">
                n={data.pairs_evaluated} named-to-named pairs
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-theme text-secondary">
                    <th className="py-1.5 pr-3">Setting</th>
                    <th className="py-1.5 pr-3">Y ranked above X</th>
                    <th className="py-1.5 pr-3">Y at Top-1</th>
                    <th className="py-1.5">Top-1 95% CI</th>
                  </tr>
                </thead>
                <tbody>
                  <tr className="border-b border-theme">
                    <th scope="row" className="py-2 pr-3 font-normal text-primary">
                      Unaware (λ = 1.0)
                    </th>
                    <td className="py-2 pr-3 font-mono">{percentage(data.unaware?.y_above_x)}</td>
                    <td className="py-2 pr-3 font-mono">{percentage(data.unaware?.y_top1)}</td>
                    <td className="py-2 font-mono text-secondary">
                      {formatCI(data.unaware?.y_top1_ci_95)}
                    </td>
                  </tr>
                  <tr>
                    <th scope="row" className="py-2 pr-3 font-normal text-primary">
                      Aware (λ = {data.lambda_aware})
                    </th>
                    <td className="py-2 pr-3 font-mono">{percentage(data.aware?.y_above_x)}</td>
                    <td className="py-2 pr-3 font-mono">{percentage(data.aware?.y_top1)}</td>
                    <td className="py-2 font-mono text-secondary">
                      {formatCI(data.aware?.y_top1_ci_95)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
            <p className="text-xs text-secondary">
              Source: <span className="font-mono">{data.source_file}</span>
            </p>
          </div>
        ))}
      </div>
    </Card>
  );
}

function CaseReplayPanel({ pairsState }) {
  const [selectedPairId, setSelectedPairId] = useState('');
  const [manualId, setManualId] = useState('');
  const [replayState, setReplayState] = useState({ loading: false, error: null, data: null });

  const runReplay = useCallback(async (pairId) => {
    const id = (pairId || '').trim();
    if (!id) return;
    setReplayState({ loading: true, error: null, data: null });
    try {
      const { data } = await evaluationAPI.replay(id, 'b1,b2,b5,b7');
      setReplayState({ loading: false, error: null, data });
    } catch (err) {
      setReplayState({ loading: false, error: describeLoadError(err).message, data: null });
    }
  }, []);

  useEffect(() => {
    const first = pairsState.pairs?.[0]?.pair_id;
    if (first && !pairsState.pairs.some((p) => p.pair_id === selectedPairId)) {
      setSelectedPairId(first);
      setManualId(first);
      runReplay(first);
    }
  }, [pairsState.pairs, runReplay, selectedPairId]);

  const data = replayState.data;

  return (
    <Card
      title="Case replay · Before vs after correction awareness"
      className="halite-tint-orange"
      actions={
        pairsState.source && (
          <span className="text-xs text-secondary">
            Pairs source: <span className="font-mono">{pairsState.source}</span>
          </span>
        )
      }
    >
      {!pairsState.available ? (
        <EmptyState
          title="Correction pairs file unavailable"
          body="correction_pairs.csv was not found on this API host. Committed aggregate metrics remain visible above."
        />
      ) : (
        <div className="space-y-4">
          <div className="rounded-xl border border-theme bg-page/40 p-3">
            <div className="flex items-center gap-1.5">
              <SparklesIcon className="h-4 w-4 text-accent-ink dark:text-accent" aria-hidden="true" />
              <span className="text-xs font-medium text-primary">Showcase case presets (2025 held-out)</span>
            </div>
            <div className="mt-2 flex flex-wrap gap-2">
              {REPLAY_SHOWCASE_PRESETS.map((preset) => (
                <button
                  key={preset.id}
                  type="button"
                  onClick={() => {
                    setSelectedPairId(preset.id);
                    setManualId(preset.id);
                    runReplay(preset.id);
                  }}
                  className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
                    selectedPairId === preset.id
                      ? 'border-accent bg-accent/15 text-accent-ink dark:text-accent'
                      : 'border-theme bg-surface text-primary hover:border-accent'
                  }`}
                >
                  <span className="font-mono">{preset.id}</span> · {preset.label}
                </button>
              ))}
            </div>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              runReplay(manualId);
            }}
            className="flex flex-wrap items-end gap-3"
          >
            <div className="min-w-[260px] flex-1">
              <label htmlFor="replay-pair-select" className="mb-1 block text-xs text-secondary">
                Select a correction pair
              </label>
              <select
                id="replay-pair-select"
                value={selectedPairId}
                onChange={(e) => {
                  const next = e.target.value;
                  setSelectedPairId(next);
                  setManualId(next);
                  runReplay(next);
                }}
                className="halite-input"
              >
                {pairsState.pairs.map((p) => (
                  <option key={p.pair_id} value={p.pair_id}>
                    {p.superseded_record_id} → {p.superseding_record_id} · {p.tail_number} (
                    {p.superseded_part || 'UNKNOWN'} → {p.superseding_part || 'UNKNOWN'})
                  </option>
                ))}
              </select>
            </div>

            <div className="w-56">
              <label htmlFor="replay-pair-input" className="mb-1 block text-xs text-secondary">
                Or enter record ID
              </label>
              <input
                id="replay-pair-input"
                type="text"
                value={manualId}
                onChange={(e) => setManualId(e.target.value)}
                placeholder="e.g. AALA2025..."
                className="halite-input font-mono text-xs"
              />
            </div>

            <Button
              type="submit"
              variant="primary"
              disabled={!manualId.trim() || replayState.loading}
            >
              {replayState.loading ? 'Replaying…' : 'Replay pair'}
            </Button>
          </form>

          {replayState.loading && <Skeleton variant="card" lines={4} />}

          {replayState.error && (
            <ErrorCard
              message={`Replay unavailable: ${replayState.error}`}
              onRetry={() => runReplay(manualId)}
            />
          )}

          {data && (
            <div className="space-y-4">
              <div className="grid gap-4 md:grid-cols-2">
                <div className="rounded-lg border border-amber-500/40 bg-amber-50/70 p-4 space-y-1.5 dark:bg-amber-500/5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-semibold text-amber-800 dark:text-amber-400">
                      Original · {data.pair?.superseded_record_id}
                    </span>
                    <Badge tone="warning">Superseded</Badge>
                  </div>
                  <p className="text-xs text-secondary">
                    Part: <span className="font-medium text-primary">{data.old_part || 'UNKNOWN'}</span>
                    {data.original?.occurred_at && ` · ${formatDate(data.original.occurred_at)}`}
                  </p>
                  <p className="text-xs text-primary whitespace-pre-wrap">
                    {data.original?.text || 'Narrative unavailable on this host (offline SDR CSV not mounted).'}
                  </p>
                </div>

                <div className="rounded-lg border border-theme bg-page/30 p-4 space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-xs font-semibold text-accent-ink dark:text-accent">
                      Correcting report · {data.pair?.superseding_record_id}
                    </span>
                    <Badge tone="accent">Target: {data.target_part || 'UNKNOWN'}</Badge>
                  </div>
                  <p className="text-xs text-secondary">
                    Part: <span className="font-medium text-primary">{data.target_part || 'UNKNOWN'}</span>
                    {data.correction?.occurred_at && ` · ${formatDate(data.correction.occurred_at)}`}
                  </p>
                  <p className="text-xs text-primary whitespace-pre-wrap">
                    {data.correction?.text || 'Narrative unavailable on this host (offline SDR CSV not mounted).'}
                  </p>
                </div>
              </div>

              {(data.comparisons || []).length > 0 ? (
                <div className="space-y-4">
                  {(data.target_rank_before != null || data.target_rank_after != null) && (
                    <div className="flex flex-wrap items-center gap-2 rounded-lg border border-theme px-3 py-2 text-xs text-secondary">
                      <span>Target part rank shift:</span>
                      <span className="font-mono font-semibold text-primary">
                        #{data.target_rank_before ?? '—'} → #{data.target_rank_after ?? '—'}
                      </span>
                      {typeof data.rank_delta === 'number' && data.rank_delta > 0 && (
                        <Badge tone="accent">Moved up ↑{data.rank_delta}</Badge>
                      )}
                    </div>
                  )}
                  <div className="grid gap-4 md:grid-cols-2">
                    {data.comparisons.map((comp) => (
                      <div key={comp.id} className="rounded-lg border border-theme p-4">
                        <h3 className="font-brand text-sm text-primary">{comp.label}</h3>
                        <ol className="mt-3 space-y-2 text-xs">
                          {(comp.top5 || []).map((row) => (
                            <li
                              key={`${comp.id}-${row.part_name}`}
                              className={`space-y-1 rounded px-2 py-1.5 ${
                                row.is_target ? 'border border-accent/40 bg-accent/10' : 'border border-theme'
                              }`}
                            >
                              <div className="flex items-center justify-between gap-2">
                                <span className="font-medium text-primary">
                                  {row.rank}. {row.part_name}
                                  {row.is_target && (
                                    <Badge tone="accent" className="ml-2">
                                      Target part
                                    </Badge>
                                  )}
                                </span>
                                <span className="font-mono text-secondary">
                                  {Number(row.score).toFixed(3)} ({row.evidence_count} rec)
                                </span>
                              </div>
                              {row.breakdown && (
                                <p className="font-mono text-[11px] text-secondary">
                                  bm25 {Number(row.breakdown.bm25 || 0).toFixed(2)} · graph {Number(row.breakdown.graph || 0).toFixed(2)}
                                  {Number(row.breakdown.validity_penalty || 0) > 0 && ` · λ=${row.breakdown.validity_penalty}`}
                                </p>
                              )}
                            </li>
                          ))}
                        </ol>
                      </div>
                    ))}
                  </div>
                  {(data.method_comparisons || []).length > 0 && (
                    <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
                      {data.method_comparisons.map((m) => (
                        <div key={m.id} className="rounded-lg border border-theme p-3">
                          <h4 className="font-brand text-xs text-primary">{m.label}</h4>
                          <ol className="mt-2 space-y-1.5 text-xs">
                            {(m.top5 || []).map((row) => (
                              <li
                                key={`${m.id}-${row.part_name}`}
                                className={`flex items-center justify-between gap-2 rounded px-2 py-1 ${
                                  row.is_target ? 'border border-accent/40 bg-accent/10 text-primary' : 'text-secondary'
                                }`}
                              >
                                <span className="truncate font-medium">
                                  {row.rank}. {row.part_name}
                                </span>
                                <span className="font-mono">{Number(row.score).toFixed(3)}</span>
                              </li>
                            ))}
                          </ol>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ) : (
                <p className="text-xs text-secondary">{data.note}</p>
              )}
            </div>
          )}
        </div>
      )}
    </Card>
  );
}

export default function EvaluationLabPage() {
  const [split, setSplit] = useState('test');
  const [metric, setMetric] = useState('top1_accuracy');
  const [artifactPage, setArtifactPage] = useState(1);
  const [state, setState] = useState({ loading: true, error: null, overview: null });
  const [pairsState, setPairsState] = useState({ available: false, source: null, pairs: [] });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setState({ loading: true, error: null, overview: null });

    Promise.all([
      evaluationAPI.overview(controller.signal),
      evaluationAPI.pairs({ split, limit: 30 }, controller.signal).catch(() => ({
        data: { available: false, source: null, pairs: [] },
      })),
    ])
      .then(([ovRes, pairsRes]) => {
        if (controller.signal.aborted) return;
        setState({ loading: false, error: null, overview: ovRes.data });
        setPairsState(pairsRes.data || { available: false, source: null, pairs: [] });
      })
      .catch((err) => {
        if (controller.signal.aborted) return;
        setState({ loading: false, error: describeLoadError(err).message, overview: null });
      });

    return () => controller.abort();
  }, [attempt, split]);

  const overview = state.overview;
  const activeRuns = useMemo(() => {
    if (!overview) return [];
    return split === 'tune' ? overview.suite_b_tune || [] : overview.suite_b_test || [];
  }, [overview, split]);

  const bestRun = useMemo(() => {
    if (!activeRuns.length) return null;
    return activeRuns.reduce(
      (best, cur) =>
        (cur?.[metric] ?? -1) > (best?.[metric] ?? -1) ? cur : best,
      activeRuns[0],
    );
  }, [activeRuns, metric]);

  const splitYear = split === 'tune' ? 2024 : 2025;
  const splitLabel = split === 'tune' ? 'selection (tune)' : 'held-out test';

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mx-auto max-w-7xl space-y-6">
        <PageHeader
          title="Evaluation Lab"
          description="Committed Suite B retrieval benchmarks, ablations, RQ3 correction awareness, and case replay."
          actions={
            <Link to="/app/search" className="halite-btn-outline">
              Open Evidence Search
            </Link>
          }
        />

        {state.loading && <Skeleton variant="card" lines={6} />}

        {!state.loading && state.error && (
          <ErrorCard
            message={`Could not load evaluation results: ${state.error}`}
            onRetry={() => setAttempt((n) => n + 1)}
          />
        )}

        {!state.loading && !state.error && overview && activeRuns.length === 0 && (overview.runs || []).length === 0 && (
          <EmptyState
            title="No evaluation runs committed"
            body="Run the offline Suite B benchmark and commit the JSON artifact under docs/mid1/logs/ to display results here."
          />
        )}

        {!state.loading && !state.error && overview && (activeRuns.length > 0 || (overview.runs || []).length > 0) && (
          <>
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div className="flex flex-wrap gap-2" role="group" aria-label="Evaluation split">
                <Button
                  variant={split === 'test' ? 'primary' : 'ghost'}
                  aria-pressed={split === 'test'}
                  onClick={() => setSplit('test')}
                >
                  2025 Held-out Test
                </Button>
                <Button
                  variant={split === 'tune' ? 'primary' : 'ghost'}
                  aria-pressed={split === 'tune'}
                  onClick={() => setSplit('tune')}
                >
                  2024 Selection (Tune)
                </Button>
              </div>

              <div className="flex flex-wrap gap-2" role="group" aria-label="Chart metric">
                {METRICS.map((m) => (
                  <Button
                    key={m.id}
                    variant={metric === m.id ? 'primary' : 'outline'}
                    aria-pressed={metric === m.id}
                    onClick={() => setMetric(m.id)}
                  >
                    {m.label}
                  </Button>
                ))}
              </div>
            </div>

            <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" aria-label="Run metadata">
              <div className="halite-card halite-tint-sky p-4">
                <dt className="text-xs text-secondary">Split & sample size</dt>
                <dd className="mt-1 font-brand text-xl text-primary">
                  {splitYear} · n={activeRuns[0]?.pairs_evaluated ?? '—'}
                </dd>
                <dd className="mt-1 text-xs text-secondary">
                  {activeRuns[0]?.pairs_skipped ?? 0} pairs skipped · {splitLabel}
                </dd>
              </div>

              <div className="halite-card halite-tint-orange p-4">
                <dt className="text-xs text-secondary">Top method ({METRICS.find((m) => m.id === metric)?.label})</dt>
                <dd className="mt-1 font-brand text-xl text-primary">
                  {bestRun ? percentage(bestRun[metric]) : '—'}
                </dd>
                <dd className="mt-1 text-xs text-secondary">
                  {bestRun ? bestRun.label || shortMethodLabel(bestRun) : '—'}
                </dd>
              </div>

              <div className="halite-card halite-tint-violet p-4">
                <dt className="text-xs text-secondary">Embedding model</dt>
                <dd className="mt-1 truncate font-mono text-sm text-primary">
                  {activeRuns.find((r) => r.embedding_model)?.embedding_model || 'N/A'}
                </dd>
                <dd className="mt-1 text-xs text-secondary">
                  Latest artifact:{' '}
                  {bestRun?.generated_at ? formatDate(bestRun.generated_at) : 'committed'}
                </dd>
              </div>

              <div className="halite-card halite-tint-emerald p-4">
                <dt className="text-xs text-secondary">Serving latency (NFR-02)</dt>
                <dd className="mt-1 font-brand text-xl text-primary">
                  {overview.latency?.p95_ms != null ? `${overview.latency.p95_ms} ms p95` : '—'}
                </dd>
                <dd className="mt-1 text-xs text-secondary">
                  {overview.latency
                    ? `p50 ${overview.latency.p50_ms} ms · target ≤ ${overview.latency.target_p95_ms} ms (n=${overview.latency.n})`
                    : 'No latency artifact'}
                </dd>
              </div>
            </dl>

            <MethodComparisonChart
              runs={activeRuns}
              splitLabel={splitLabel}
              splitYear={splitYear}
              metric={metric}
            />

            <LiveSmokeSection liveSmoke={overview.live_smoke} />

            <Card title={`Suite B comparison & ablation table (${splitYear} ${splitLabel})`}>
              <div className="overflow-x-auto">
                <table className="w-full min-w-[44rem] text-left text-sm">
                  <thead>
                    <tr className="border-b border-theme text-xs text-secondary">
                      <th scope="col" className="py-2 pr-3">Method</th>
                      <th scope="col" className="py-2 pr-3">Top-1</th>
                      <th scope="col" className="py-2 pr-3">Top-1 95% CI</th>
                      <th scope="col" className="py-2 pr-3">Top-3</th>
                      <th scope="col" className="py-2 pr-3">Top-5</th>
                      <th scope="col" className="py-2 pr-3">Pairs</th>
                      <th scope="col" className="py-2">Committed file</th>
                    </tr>
                  </thead>
                  <tbody>
                    {activeRuns.map((run) => {
                      const isBest =
                        bestRun && (run.method_key || run.ranker) === (bestRun.method_key || bestRun.ranker);
                      return (
                        <tr
                          key={`${run.method_key || run.ranker}-${run.source_file}`}
                          className={`border-b border-theme ${isBest ? 'bg-accent/10' : ''}`}
                        >
                          <th scope="row" className="py-2.5 pr-3 font-medium text-primary">
                            {run.label || shortMethodLabel(run)}
                            {isBest && (
                              <Badge tone="accent" className="ml-2">
                                Best
                              </Badge>
                            )}
                          </th>
                          <td className="py-2.5 pr-3 font-mono">{percentage(run.top1_accuracy)}</td>
                          <td className="py-2.5 pr-3 font-mono text-xs text-secondary">
                            {formatCI(run.top1_ci_95)}
                          </td>
                          <td className="py-2.5 pr-3 font-mono">{percentage(run.top3_accuracy)}</td>
                          <td className="py-2.5 pr-3 font-mono">{percentage(run.top5_accuracy)}</td>
                          <td className="py-2.5 pr-3 font-mono text-xs">
                            {run.pairs_evaluated}
                            {run.pairs_skipped ? ` (${run.pairs_skipped} skipped)` : ''}
                          </td>
                          <td className="py-2.5 font-mono text-xs text-secondary">{run.source_file}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {overview.b6_weights?.weights && (
                <div className="mt-4 rounded-lg border border-theme bg-page/40 p-3 text-xs text-secondary">
                  <p className="font-medium text-primary">
                    B6 2024 coordinate-ascent weights ({overview.b6_weights.source_file})
                  </p>
                  <p className="mt-1 font-mono">
                    a_bm25={overview.b6_weights.weights.a_bm25}, b_dense={overview.b6_weights.weights.b_dense},
                    c_scope={overview.b6_weights.weights.c_scope}, e_recency={overview.b6_weights.weights.e_recency},
                    mean_mrr={overview.b6_weights.mean_mrr}
                  </p>
                  {overview.b6_weights.note && <p className="mt-1">{overview.b6_weights.note}</p>}
                </div>
              )}
            </Card>

            <RQ3Section rq3={overview.rq3} />

            <CaseReplayPanel pairsState={pairsState} />

            <details className="halite-card p-4 text-sm text-secondary">
              <summary className="cursor-pointer font-medium text-primary">
                Committed artifact files ({(overview.artifacts || []).length})
              </summary>
              <ul className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3 font-mono text-xs">
                {(overview.artifacts || [])
                  .slice((artifactPage - 1) * ARTIFACTS_PAGE_SIZE, artifactPage * ARTIFACTS_PAGE_SIZE)
                  .map((a) => (
                  <li key={a.path} className="rounded border border-theme px-3 py-2 text-primary">
                    {a.path}
                  </li>
                ))}
              </ul>
              <Pagination
                page={artifactPage}
                pageSize={ARTIFACTS_PAGE_SIZE}
                total={(overview.artifacts || []).length}
                onPageChange={setArtifactPage}
                itemLabel="artifact files"
              />
            </details>
          </>
        )}
      </div>
    </div>
  );
}
