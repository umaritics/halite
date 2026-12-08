import { memo, useId, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Badge } from '../../components/ui';
import { RESEARCH_COLOURS } from '../../components/ui/ResearchChart';

const fmt = (value) => (Number.isFinite(Number(value)) ? new Intl.NumberFormat().format(Number(value)) : '—');
const pctNumber = (part, total) => (total > 0 ? Math.round((part / total) * 100) : 0);
const pct = (part, total) => `${pctNumber(part, total)}%`;

export function DashboardMotionStyles() {
  return (
    <style>{`
      @keyframes haliteFadeUp {
        from { opacity: 0.92; transform: translateY(4px); }
        to { opacity: 1; transform: translateY(0); }
      }
      .halite-dash-rise {
        animation: haliteFadeUp 180ms cubic-bezier(0.22, 1, 0.36, 1) both;
        animation-delay: var(--halite-delay, 0ms);
      }
      .halite-card-interactive {
        transition: transform 200ms cubic-bezier(0.22, 1, 0.36, 1), border-color 200ms ease, box-shadow 200ms ease;
      }
      .halite-card-interactive:hover {
        transform: translateY(-2px);
        border-color: #E8650A;
        box-shadow: 0 10px 28px -12px rgba(232, 101, 10, 0.22);
      }
      @media (prefers-reduced-motion: reduce) {
        .halite-dash-rise { animation: none; }
        .halite-card-interactive { transition: border-color 150ms ease; }
        .halite-card-interactive:hover { transform: none; box-shadow: none; }
      }
    `}</style>
  );
}

export function formatShortDate(value) {
  if (!value) return '';
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return '';
  return parsed.toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: 'numeric' });
}

export const SystemStatusStrip = memo(SystemStatusStripImpl);
function SystemStatusStripImpl({ health }) {
  if (!health?.graph_mode) return null;
  const items = [
    {
      label: 'Graph',
      value: health.graph_mode === 'neo4j' ? 'Neo4j live' : health.graph_mode,
      ok: health.graph_mode === 'neo4j',
    },
    {
      label: 'Model',
      value:
        health.chat_llm_mode === 'live' && health.chat_llm_model
          ? health.chat_llm_model
          : health.llm_mode === 'live'
            ? (health.model || 'Live')
            : 'Fallback mode',
      ok: health.chat_llm_mode === 'live' || health.llm_mode === 'live',
    },
    {
      label: 'Corpus',
      value: health.maintenance_corpus_loaded
        ? `${fmt(health.maintenance_record_count)} records`
        : 'Not loaded',
      ok: Boolean(health.maintenance_corpus_loaded),
    },
  ];
  return (
    <ul aria-label="System connection summary" className="flex flex-wrap items-center gap-2">
      {items.map((item) => (
        <li
          key={item.label}
          className="inline-flex items-center gap-1.5 rounded-full border border-theme bg-page/40 px-2.5 py-1 text-xs"
        >
          <span className="relative flex h-2 w-2" aria-hidden="true">
            {item.ok && (
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-60 motion-reduce:animate-none" />
            )}
            <span
              className={`relative inline-flex h-2 w-2 rounded-full ${
                item.ok ? 'bg-emerald-500' : 'bg-amber-500'
              }`}
            />
          </span>
          <span className="text-secondary">{item.label}:</span>
          <span className="font-mono text-primary">{item.value}</span>
        </li>
      ))}
    </ul>
  );
}

const INTEGRITY_SEGMENTS = [
  { label: 'Awaiting review', short: 'Awaiting', color: '#E8650A' },
  { label: 'Linked automatically', short: 'Automatic', color: '#0284C7' },
  { label: 'Linked by citation', short: 'Citation', color: '#8B5CF6' },
  { label: 'Decided by reviewers', short: 'Reviewed', color: '#059669' },
];

export const IntegrityDonutCard = memo(IntegrityDonutCardImpl);
function IntegrityDonutCardImpl({ stats = [] }) {
  const [hovered, setHovered] = useState(null);
  const byLabel = new Map(stats.map((s) => [s.label, Number(s.value)]));
  const segments = INTEGRITY_SEGMENTS
    .map((seg) => ({ ...seg, value: byLabel.get(seg.label) }))
    .filter((seg) => Number.isFinite(seg.value) && seg.value > 0);
  const total = segments.reduce((sum, seg) => sum + seg.value, 0);
  if (!total) return null;

  const awaiting = byLabel.get('Awaiting review') || 0;
  const resolvedShare = pctNumber(Math.max(0, total - awaiting), total);
  const activeSlice = segments.find((s) => s.short === hovered) || null;

  return (
    <div className="mt-4 border-t border-theme pt-3.5">
      <div className="flex items-center gap-3.5">
        <div className="relative shrink-0" aria-hidden="true">
          <PieChart width={96} height={96}>
            <Pie
              data={segments}
              dataKey="value"
              nameKey="short"
              cx="50%"
              cy="50%"
              innerRadius={29}
              outerRadius={44}
              paddingAngle={2}
              stroke="none"
              isAnimationActive={false}
              onMouseEnter={(_, idx) => setHovered(segments[idx]?.short ?? null)}
              onMouseLeave={() => setHovered(null)}
            >
              {segments.map((seg) => (
                <Cell
                  key={seg.label}
                  fill={seg.color}
                  opacity={!hovered || hovered === seg.short ? 1 : 0.35}
                />
              ))}
            </Pie>
            <Tooltip
              content={({ active, payload }) => {
                const row = payload?.[0]?.payload;
                if (!active || !row) return null;
                return (
                  <div className="halite-card px-2.5 py-1.5 text-[11px] text-primary shadow-lg">
                    <p className="font-medium">{row.label}</p>
                    <p className="font-mono text-accent">{pct(row.value, total)} share</p>
                  </div>
                );
              }}
            />
          </PieChart>
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
            <span className="font-brand text-xs tabular-nums text-primary">
              {activeSlice ? pct(activeSlice.value, total) : `${resolvedShare}%`}
            </span>
            <span className="text-[9px] uppercase tracking-wider text-secondary">
              {activeSlice ? activeSlice.short : 'settled'}
            </span>
          </div>
        </div>

        <div className="min-w-0 flex-1 space-y-1.5">
          <p className="text-[11px] font-medium uppercase tracking-wider text-secondary">
            Corpus resolution mix
          </p>
          <ul className="space-y-1 text-xs">
            {segments.map((seg) => (
              <li
                key={seg.label}
                onMouseEnter={() => setHovered(seg.short)}
                onMouseLeave={() => setHovered(null)}
                className="flex items-center justify-between gap-2 rounded px-1 py-0.5 transition hover:bg-page/50"
              >
                <span className="flex min-w-0 items-center gap-1.5 text-secondary">
                  <span
                    aria-hidden="true"
                    className="h-2 w-2 shrink-0 rounded-full"
                    style={{ backgroundColor: seg.color }}
                  />
                  <span className="truncate">{seg.short}</span>
                </span>
                <span className="font-mono text-[11px] text-primary">{pct(seg.value, total)}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
}

export const SessionsDonutCard = memo(SessionsDonutCardImpl);
function SessionsDonutCardImpl({ stats = [], detail }) {
  const [hovered, setHovered] = useState(null);
  const byLabel = new Map(stats.map((s) => [s.label, Number(s.value)]));
  const open = Number.isFinite(Number(detail?.open))
    ? Number(detail.open)
    : Number(byLabel.get('Open investigations') || 0);
  const closed = Number.isFinite(Number(detail?.closed))
    ? Number(detail.closed)
    : Number(byLabel.get('Closed investigations') || 0);
  const total = open + closed;
  if (!total) return null;

  const slices = [
    { name: 'Open', value: open, color: '#E8650A' },
    { name: 'Closed', value: closed, color: '#059669' },
  ].filter((s) => s.value > 0);
  const closedPct = pctNumber(closed, total);
  const activeSlice = slices.find((s) => s.name === hovered) || null;

  return (
    <div className="mt-4 border-t border-theme pt-3.5">
      <div className="flex items-center gap-3.5">
        <div className="relative shrink-0" aria-hidden="true">
          <PieChart width={96} height={96}>
            <Pie
              data={slices}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              innerRadius={29}
              outerRadius={44}
              paddingAngle={2}
              stroke="none"
              isAnimationActive={false}
              onMouseEnter={(_, idx) => setHovered(slices[idx]?.name ?? null)}
              onMouseLeave={() => setHovered(null)}
            >
              {slices.map((slice) => (
                <Cell
                  key={slice.name}
                  fill={slice.color}
                  opacity={!hovered || hovered === slice.name ? 1 : 0.35}
                />
              ))}
            </Pie>
          </PieChart>
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
            <span className="font-brand text-xs tabular-nums text-primary">
              {activeSlice ? pct(activeSlice.value, total) : `${closedPct}%`}
            </span>
            <span className="text-[9px] uppercase tracking-wider text-secondary">
              {activeSlice ? activeSlice.name : 'closed'}
            </span>
          </div>
        </div>

        <div className="min-w-0 flex-1 space-y-1.5">
          <p className="text-[11px] font-medium uppercase tracking-wider text-secondary">
            Session lifecycle
          </p>
          <ul className="space-y-1 text-xs">
            {slices.map((slice) => (
              <li
                key={slice.name}
                onMouseEnter={() => setHovered(slice.name)}
                onMouseLeave={() => setHovered(null)}
                className="flex items-center justify-between gap-2 rounded px-1 py-0.5 transition hover:bg-page/50"
              >
                <span className="flex items-center gap-1.5 text-secondary">
                  <span
                    aria-hidden="true"
                    className="h-2 w-2 rounded-full"
                    style={{ backgroundColor: slice.color }}
                  />
                  {slice.name}
                </span>
                <span className="font-mono text-[11px] text-primary">{pct(slice.value, total)}</span>
              </li>
            ))}
          </ul>
          {detail?.turns != null && (
            <p className="text-[11px] text-secondary">
              <span className="font-mono text-primary">{fmt(detail.turns)}</span> turns ·{' '}
              <span className="font-mono text-primary">{fmt(detail.with_outcome)}</span> with finding
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

export const RetrievalBenchmarkVisual = memo(RetrievalBenchmarkVisualImpl);
function RetrievalBenchmarkVisualImpl({ widget, evaluationOverview }) {
  const runs = (evaluationOverview?.suite_b_test || []).filter(
    (r) => typeof r?.top1_accuracy === 'number',
  );
  const picks = runs
    .filter((r) => ['b0', 'b2', 'b5', 'b7_lite', 'b7_full'].includes((r.method_key || '').toLowerCase()))
    .slice(0, 5);
  const maxAcc = Math.max(...picks.map((r) => r.top1_accuracy), 0.01);

  return (
    <div className="mt-4 space-y-3 border-t border-theme pt-3.5">
      <div className="flex flex-wrap items-center gap-2 text-xs">
        {widget?.mode && <Badge tone="accent">{widget.mode}</Badge>}
        {widget?.ranker_version && (
          <span className="rounded-md border border-theme px-2 py-0.5 font-mono text-[11px] text-secondary">
            {widget.ranker_version}
          </span>
        )}
      </div>

      {picks.length > 0 && (
        <div className="space-y-1.5">
          <p className="text-[11px] font-medium uppercase tracking-wider text-secondary">
            2025 Suite B Top-1 benchmark
          </p>
          {picks.map((run) => {
            const key = (run.method_key || run.ranker || '').toUpperCase();
            const label = key === 'B7_FULL' ? 'B7 (V2)' : key === 'B7_LITE' ? 'B7-LITE' : key;
            const width = Math.max(8, Math.round((run.top1_accuracy / maxAcc) * 100));
            const isHighlighted = key.startsWith('B7') || key.startsWith('B5');
            return (
              <div key={key} className="space-y-0.5">
                <div className="flex items-center justify-between text-[11px]">
                  <span className={isHighlighted ? 'font-medium text-primary' : 'text-secondary'}>
                    {label}
                  </span>
                  <span className="font-mono text-primary">
                    {(run.top1_accuracy * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="h-1.5 overflow-hidden rounded-full bg-page" aria-hidden="true">
                  <div
                    className={`h-full rounded-full transition-[width] duration-500 ${
                      key.startsWith('B7') ? 'bg-emerald-500' : isHighlighted ? 'bg-accent' : 'bg-sky-500/75'
                    }`}
                    style={{ width: `${width}%` }}
                  />
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

export const DecisionResearchSpotlight = memo(DecisionResearchSpotlightImpl);
function DecisionResearchSpotlightImpl({ publication }) {
  const held = publication?.held_out;
  const policy = publication?.selected_policy;
  const igRow = held?.stopping?.find(
    (row) =>
      row.cohort === 'all_attributes' &&
      row.availability === 'primary_all' &&
      row.stratum === 'all' &&
      row.strategy === 'information_gain',
  );
  if (!held || !policy || !igRow) return null;

  const answered = igRow.chosen.n_answered;
  const abstained = igRow.chosen.n_pairs - answered;
  const slices = [
    { name: 'Answered', value: answered, color: '#059669' },
    { name: 'Abstained', value: abstained, color: '#D97706' },
  ].filter((s) => s.value > 0);

  return (
    <section
      aria-label="Decision policy benchmark spotlight"
      className="halite-dash-rise halite-card halite-card-interactive p-5"
      style={{ '--halite-delay': '180ms' }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-theme pb-3">
        <div>
          <h2 className="font-brand text-base text-primary">Decision policy · {held.year} held-out</h2>
          <p className="text-xs text-secondary">
            Frozen information-gain abstention benchmark (n={igRow.chosen.n_pairs} pairs)
          </p>
        </div>
        <Link className="text-xs font-medium text-accent hover:underline" to="/app/investigations/experiments">
          Inspect curves →
        </Link>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-5">
        <div className="relative shrink-0" aria-hidden="true">
          <PieChart width={104} height={104}>
            <Pie
              data={slices}
              dataKey="value"
              nameKey="name"
              cx="50%"
              cy="50%"
              innerRadius={32}
              outerRadius={47}
              paddingAngle={2}
              stroke="none"
              isAnimationActive={false}
            >
              {slices.map((s) => (
                <Cell key={s.name} fill={s.color} />
              ))}
            </Pie>
          </PieChart>
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
            <span className="font-brand text-xs text-primary">
              {igRow.chosen.n_correct_top1}/{answered}
            </span>
            <span className="text-[9px] uppercase tracking-wider text-secondary">top-1</span>
          </div>
        </div>

        <dl className="grid flex-1 grid-cols-2 gap-3 text-xs sm:grid-cols-3">
          <div className="rounded-lg border border-theme/70 bg-page/40 p-2.5">
            <dt className="text-secondary">Thresholds</dt>
            <dd className="mt-0.5 font-mono text-sm text-primary">
              τ={policy.parameters.tau_answer.toFixed(2)} · g={policy.parameters.g_min.toFixed(2)}
            </dd>
          </div>
          <div className="rounded-lg border border-theme/70 bg-page/40 p-2.5">
            <dt className="text-secondary">Answered accuracy</dt>
            <dd className="mt-0.5 font-mono text-sm text-emerald-700 dark:text-emerald-400">
              {(igRow.chosen.accuracy_top1 * 100).toFixed(1)}%
            </dd>
          </div>
          <div className="rounded-lg border border-theme/70 bg-page/40 p-2.5">
            <dt className="text-secondary">Named-top ECE</dt>
            <dd className="mt-0.5 font-mono text-sm text-primary">
              {igRow.named_top_ece.value.toFixed(3)}
            </dd>
          </div>
        </dl>
      </div>
    </section>
  );
}

const AXIS_STYLE = { fill: 'currentColor', fontSize: 11 };

export const FleetTelemetrySection = memo(FleetTelemetrySectionImpl);
function FleetTelemetrySectionImpl({ insights }) {
  const areaGradId = useId();
  if (!insights || !insights.n_records) return null;

  const monthly = (insights.by_month || []).slice(-24);
  const chapters = (insights.by_ata_chapter || []).slice(0, 8).map((row) => ({
    ...row,
    label: row.chapter === 'unknown' ? 'Unknown' : `ATA ${row.chapter}`,
  }));
  const repeats = (insights.repeat_faults || []).slice(0, 5);
  const corrections = insights.corrections || {};
  const rangeText = insights.date_range?.from && insights.date_range?.to
    ? `${insights.date_range.from} to ${insights.date_range.to}`
    : 'Recorded span';

  const correctionSlices = [
    { name: 'Citation', value: Number(corrections.linked_by_citation || 0), color: '#8B5CF6' },
    { name: 'Automatic', value: Number(corrections.linked_automatically || 0), color: '#0284C7' },
    { name: 'Reviewer', value: Number(corrections.decided_by_reviewer || 0), color: '#059669' },
  ].filter((s) => s.value > 0);

  return (
    <section
      aria-label="Fleet telemetry"
      className="halite-dash-rise space-y-4"
      style={{ '--halite-delay': '160ms' }}
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <h2 className="font-brand text-lg text-primary">Fleet telemetry</h2>
          <Badge tone="neutral">{insights.label || 'Descriptive · not a prediction'}</Badge>
          <span className="text-xs text-secondary">{rangeText}</span>
        </div>
        <Link className="text-xs font-medium text-accent hover:underline" to="/app/integrity/insights">
          Open full fleet insights →
        </Link>
      </div>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div className="halite-card halite-tint-sky halite-card-interactive p-4">
          <p className="text-xs text-secondary">Service records</p>
          <p className="mt-1 font-brand text-2xl tabular-nums text-primary">{fmt(insights.n_records)}</p>
          <p className="mt-1 text-[11px] text-secondary">
            {fmt(insights.n_records - (insights.records_without_date || 0))} dated entries
          </p>
        </div>
        <div className="halite-card halite-tint-emerald halite-card-interactive p-4">
          <p className="text-xs text-secondary">Aircraft tracked</p>
          <p className="mt-1 font-brand text-2xl tabular-nums text-primary">{fmt(insights.n_aircraft)}</p>
          <p className="mt-1 text-[11px] text-secondary">Unique tail numbers in graph</p>
        </div>
        <div className="halite-card halite-tint-violet halite-card-interactive flex items-center justify-between gap-3 p-4">
          <div className="min-w-0">
            <p className="text-xs text-secondary">Corrected records</p>
            <p className="mt-1 font-brand text-2xl tabular-nums text-primary">
              {fmt(corrections.total_corrected)}
            </p>
            <p className="mt-1 text-[11px] text-secondary">Superseded chains</p>
          </div>
          {correctionSlices.length > 0 && (
            <div className="shrink-0" aria-hidden="true">
              <PieChart width={56} height={56}>
                <Pie
                  data={correctionSlices}
                  dataKey="value"
                  cx="50%"
                  cy="50%"
                  innerRadius={16}
                  outerRadius={26}
                  paddingAngle={2}
                  stroke="none"
                  isAnimationActive={false}
                >
                  {correctionSlices.map((s) => (
                    <Cell key={s.name} fill={s.color} />
                  ))}
                </Pie>
              </PieChart>
            </div>
          )}
        </div>
        <div className="halite-card halite-tint-orange halite-card-interactive p-4">
          <p className="text-xs text-secondary">Recurring fault windows</p>
          <p className="mt-1 font-brand text-2xl tabular-nums text-primary">
            {fmt(insights.repeat_faults_total)}
          </p>
          <p className="mt-1 text-[11px] text-secondary">≥3 same-part faults in 365 days</p>
        </div>
      </div>

      {(monthly.length > 0 || chapters.length > 0) && (
        <div className="grid gap-4 xl:grid-cols-12">
          {monthly.length > 0 && (
            <figure className="halite-card min-w-0 p-5 xl:col-span-7">
              <div>
                <h3 className="font-brand text-base text-primary">Monthly fault reports</h3>
                <p className="text-xs text-secondary">
                  Occurrence-date distribution · {monthly.length} months shown
                </p>
              </div>
              <div className="mt-3 min-w-0 text-secondary" aria-hidden="true">
                <AreaChart
                  responsive
                  data={monthly}
                  style={{ width: '100%', height: 220 }}
                  margin={{ top: 8, right: 12, bottom: 4, left: 0 }}
                >
                  <defs>
                    <linearGradient id={areaGradId} x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#E8650A" stopOpacity={0.34} />
                      <stop offset="95%" stopColor="#E8650A" stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" opacity={0.22} />
                  <XAxis dataKey="month" tick={AXIS_STYLE} minTickGap={28} />
                  <YAxis allowDecimals={false} tick={AXIS_STYLE} width={38} />
                  <Tooltip
                    content={({ active, payload }) => {
                      const row = payload?.[0]?.payload;
                      if (!active || !row) return null;
                      return (
                        <div className="halite-card px-3 py-2 text-xs text-primary">
                          <p className="font-mono text-secondary">{row.month}</p>
                          <p className="font-semibold">{fmt(row.count)} records</p>
                        </div>
                      );
                    }}
                  />
                  <Area
                    type="monotone"
                    dataKey="count"
                    stroke="#E8650A"
                    strokeWidth={2}
                    fill={`url(#${areaGradId})`}
                    isAnimationActive={false}
                  />
                </AreaChart>
              </div>
              <details className="mt-2 text-xs text-secondary">
                <summary className="cursor-pointer hover:text-primary">View monthly counts</summary>
                <div className="mt-2 max-h-40 overflow-y-auto">
                  <table className="w-full text-left">
                    <thead>
                      <tr className="border-b border-theme">
                        <th className="py-1 font-medium">Month</th>
                        <th className="py-1 text-right font-medium">Records</th>
                      </tr>
                    </thead>
                    <tbody>
                      {monthly.map((row) => (
                        <tr key={row.month} className="border-b border-theme/50">
                          <td className="py-1 font-mono">{row.month}</td>
                          <td className="py-1 text-right tabular-nums">{fmt(row.count)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            </figure>
          )}

          {chapters.length > 0 && (
            <figure className="halite-card min-w-0 p-5 xl:col-span-5">
              <div>
                <h3 className="font-brand text-base text-primary">Top ATA system chapters</h3>
                <p className="text-xs text-secondary">
                  By 2-digit JASC prefix · top {chapters.length} chapters
                </p>
              </div>
              <div className="mt-3 min-w-0 text-secondary" aria-hidden="true">
                <BarChart
                  responsive
                  data={chapters}
                  layout="vertical"
                  style={{ width: '100%', height: Math.max(180, chapters.length * 26 + 24) }}
                  margin={{ top: 4, right: 16, bottom: 4, left: 4 }}
                >
                  <CartesianGrid strokeDasharray="3 3" opacity={0.22} />
                  <XAxis type="number" allowDecimals={false} tick={AXIS_STYLE} />
                  <YAxis type="category" dataKey="label" tick={AXIS_STYLE} width={68} interval={0} />
                  <Tooltip
                    content={({ active, payload }) => {
                      const row = payload?.[0]?.payload;
                      if (!active || !row) return null;
                      return (
                        <div className="halite-card px-3 py-2 text-xs text-primary">
                          <p className="font-medium">{row.label}</p>
                          <p className="font-mono">{fmt(row.count)} records</p>
                        </div>
                      );
                    }}
                  />
                  <Bar
                    dataKey="count"
                    fill={RESEARCH_COLOURS.ours}
                    radius={[0, 4, 4, 0]}
                    isAnimationActive={false}
                  />
                </BarChart>
              </div>
              <details className="mt-2 text-xs text-secondary">
                <summary className="cursor-pointer hover:text-primary">View ATA chapter counts</summary>
                <div className="mt-2 max-h-40 overflow-y-auto">
                  <table className="w-full text-left">
                    <thead>
                      <tr className="border-b border-theme">
                        <th className="py-1 font-medium">Chapter</th>
                        <th className="py-1 text-right font-medium">Records</th>
                      </tr>
                    </thead>
                    <tbody>
                      {chapters.map((row) => (
                        <tr key={row.label} className="border-b border-theme/50">
                          <td className="py-1 font-mono">{row.label}</td>
                          <td className="py-1 text-right tabular-nums">{fmt(row.count)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            </figure>
          )}
        </div>
      )}

      {repeats.length > 0 && (
        <div className="halite-card p-5">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="font-brand text-base text-primary">Recurring part alerts</h3>
              <p className="text-xs text-secondary">
                Same component reported ≥3 times on the same aircraft within 365 days
              </p>
            </div>
            <Link className="text-xs font-medium text-accent hover:underline" to="/app/integrity/insights">
              All {fmt(insights.repeat_faults_total)} alerts →
            </Link>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[34rem] text-left text-xs">
              <thead>
                <tr className="border-b border-theme text-secondary">
                  <th className="py-2 pr-3 font-medium">Aircraft</th>
                  <th className="py-2 pr-3 font-medium">Part</th>
                  <th className="py-2 pr-3 font-medium">Occurrences</th>
                  <th className="py-2 font-medium">Window</th>
                </tr>
              </thead>
              <tbody>
                {repeats.map((row) => (
                  <tr
                    key={`${row.tail_number}:${row.part_name}:${row.first}`}
                    className="border-b border-theme/60 last:border-b-0"
                  >
                    <td className="py-2 pr-3 font-mono text-primary">
                      {row.asset_id ? (
                        <Link
                          className="text-accent hover:underline"
                          to={`/app/asset-history/${encodeURIComponent(row.asset_id)}`}
                        >
                          {row.tail_number || row.asset_id}
                        </Link>
                      ) : (
                        row.tail_number || '—'
                      )}
                    </td>
                    <td className="py-2 pr-3 font-medium text-primary">{row.part_name}</td>
                    <td className="py-2 pr-3">
                      <Badge tone="warning">{row.count}× in 365d</Badge>
                    </td>
                    <td className="py-2 font-mono text-secondary">
                      {row.first} → {row.last}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}

export const InvestigationSummaryRow = memo(InvestigationSummaryRowImpl);
function InvestigationSummaryRowImpl({ item }) {
  const isClosed = item.status === 'closed';
  const dateLabel = formatShortDate(item.updated_at || item.created_at);
  return (
    <li className="flex flex-wrap items-start justify-between gap-3 border-t border-theme py-3 transition-colors first:border-t-0 first:pt-0 hover:bg-page/30">
      <div className="min-w-0 flex-1 space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <Link
            className="text-sm font-medium text-primary hover:text-accent hover:underline"
            to={`/app/investigations/${encodeURIComponent(item.id)}`}
          >
            {item.title}
          </Link>
          <Badge tone={isClosed ? 'success' : 'accent'}>{item.status}</Badge>
          {item.outcome_part && <Badge tone="neutral">Found: {item.outcome_part}</Badge>}
        </div>
        <p className="text-xs text-secondary">
          <span className="font-mono text-primary">{item.asset_tail || 'All fleet'}</span>
          {' · '}
          {item.turn_count} {item.turn_count === 1 ? 'turn' : 'turns'}
          {dateLabel ? ` · ${dateLabel}` : ''}
        </p>
      </div>
      <Link
        className="shrink-0 text-xs font-medium text-accent hover:underline"
        to={`/app/investigations/${encodeURIComponent(item.id)}`}
      >
        {isClosed ? 'Review →' : 'Resume →'}
      </Link>
    </li>
  );
}
