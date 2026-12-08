import { memo, useMemo, useState } from 'react';
import { Cell, Pie, PieChart, Tooltip } from 'recharts';
import CopilotMarkdown from '../../components/CopilotMarkdown';
import { Badge } from '../../components/ui';

const DECISION_META = {
  answer: {
    label: 'Answer',
    tone: 'success',
    dot: 'bg-emerald-500',
  },
  ask: {
    label: 'Clarification needed',
    tone: 'accent',
    dot: 'bg-accent',
  },
  abstain: {
    label: 'Insufficient evidence',
    tone: 'warning',
    dot: 'bg-amber-500',
  },
  report: {
    label: 'Record summary',
    tone: 'neutral',
    dot: 'bg-sky-500',
  },
};

const DONUT_COLOURS = ['#E8650A', '#0284C7', '#8B5CF6', '#059669', '#D97706', '#64748B'];
const INITIAL_BAR_LIMIT = 6;

export function DecisionBadge({ response }) {
  const pending = response?.policy_status === 'not_configured';
  const experimental = response?.policy_status === 'experimental';
  const meta = DECISION_META[response?.decision];
  const heading = pending ? 'Decision policy pending' : (meta?.label || 'Historical evidence');

  return (
    <div role="status" className="space-y-1.5 rounded-xl border border-theme/80 bg-surface/60 px-3.5 py-2.5 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span
            aria-hidden="true"
            className={`h-2 w-2 rounded-full ${pending ? 'bg-slate-400 dark:bg-slate-500' : (meta?.dot || 'bg-slate-400 dark:bg-slate-500')}`}
          />
          <strong className="font-brand text-xs tracking-wide text-primary">{heading}</strong>
          <Badge tone={pending ? 'neutral' : (meta?.tone || 'neutral')}>
            {pending ? 'Unconfigured' : (response?.decision || 'evidence')}
          </Badge>
        </div>
        {experimental && <Badge tone="warning">Experimental settings</Badge>}
      </div>
      {experimental && (
        <p className="text-[11px] text-secondary">
          Experimental guidance — decision settings are still being evaluated.
        </p>
      )}
      {response?.decision_reason && (
        <p className="text-xs leading-relaxed text-secondary">{response.decision_reason}</p>
      )}
    </div>
  );
}

export const BeliefBars = memo(BeliefBarsImpl);
function BeliefBarsImpl({ beliefs, previousBeliefs }) {
  const [expanded, setExpanded] = useState(false);
  const [hoveredName, setHoveredName] = useState(null);

  const hasHypotheses = Array.isArray(beliefs?.hypotheses);

  const named = useMemo(() => {
    if (!hasHypotheses) return [];
    return beliefs.hypotheses.map((item, idx) => ({
      ...item,
      rank: idx + 1,
      key: `part:${item.part_name}`,
      isOther: false,
    }));
  }, [hasHypotheses, beliefs]);

  const prevMap = useMemo(() => {
    const map = new Map();
    if (Array.isArray(previousBeliefs?.hypotheses)) {
      previousBeliefs.hypotheses.forEach((h, idx) => {
        map.set(h.part_name, { belief: h.belief, rank: idx + 1 });
      });
    }
    return map;
  }, [previousBeliefs]);

  const pieSlices = useMemo(() => {
    if (!hasHypotheses) return [];
    const slices = named.slice(0, 5).map((item, idx) => ({
      name: item.part_name,
      value: Math.max(0, Number(item.belief) || 0),
      color: DONUT_COLOURS[idx % 5],
    }));
    const tailSum = named
      .slice(5)
      .reduce((acc, item) => acc + Math.max(0, Number(item.belief) || 0), 0);
    const otherVal = (Number.isFinite(beliefs?.other) ? Math.max(0, beliefs.other) : 0) + tailSum;
    if (otherVal > 0) {
      slices.push({
        name: named.length > 5 ? 'Remaining & other' : 'Other / outside ranking',
        value: otherVal,
        color: DONUT_COLOURS[5],
      });
    }
    return slices.filter((s) => s.value > 0);
  }, [hasHypotheses, named, beliefs?.other]);

  if (!hasHypotheses) return null;

  const hasMore = named.length > INITIAL_BAR_LIMIT;
  const visibleNamed = expanded || !hasMore ? named : named.slice(0, INITIAL_BAR_LIMIT);
  const items = [...visibleNamed];
  if (Number.isFinite(beliefs.other)) {
    items.push({
      key: 'other-bucket',
      part_name: 'Other / outside ranking',
      belief: beliefs.other,
      isOther: true,
    });
  }

  const hoveredSlice = pieSlices.find((s) => s.name === hoveredName) || null;
  const entropyDelta =
    Number.isFinite(beliefs.entropy) && Number.isFinite(previousBeliefs?.entropy)
      ? beliefs.entropy - previousBeliefs.entropy
      : null;

  return (
    <section className="halite-card p-4 sm:p-5" aria-label="Relative support">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="font-brand text-base text-primary">Relative support</h2>
          <p className="mt-0.5 text-[11px] leading-relaxed text-secondary">
            {beliefs.calibrated ? 'Fitted historical support.' : 'Uncalibrated historical support.'}{' '}
            Other covers outcomes outside this ranking.
          </p>
        </div>
        <Badge tone={beliefs.calibrated ? 'success' : 'neutral'}>
          {beliefs.calibrated ? 'Fitted' : 'Uncalibrated'}
        </Badge>
      </div>

      {pieSlices.length > 0 && (
        <div className="mt-3 flex items-center gap-4 rounded-xl border border-theme/70 bg-page/40 p-3">
          <div className="relative shrink-0" aria-hidden="true">
            <PieChart width={112} height={112}>
              <Pie
                data={pieSlices}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                innerRadius={34}
                outerRadius={50}
                paddingAngle={2}
                stroke="none"
                isAnimationActive={false}
                onMouseEnter={(_, idx) => setHoveredName(pieSlices[idx]?.name ?? null)}
                onMouseLeave={() => setHoveredName(null)}
              >
                {pieSlices.map((slice) => (
                  <Cell
                    key={slice.name}
                    fill={slice.color}
                    opacity={!hoveredName || hoveredName === slice.name ? 1 : 0.38}
                  />
                ))}
              </Pie>
              <Tooltip
                content={({ active, payload }) => {
                  const row = payload?.[0]?.payload;
                  if (!active || !row) return null;
                  return (
                    <div className="halite-card px-2.5 py-1.5 text-[11px] text-primary shadow-lg">
                      <p className="font-medium">{row.name}</p>
                      <p className="font-mono text-accent">{(row.value * 100).toFixed(1)}%</p>
                    </div>
                  );
                }}
              />
            </PieChart>
            <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
              <span className="font-mono text-xs font-semibold tabular-nums text-primary">
                {hoveredSlice
                  ? `${(hoveredSlice.value * 100).toFixed(0)}%`
                  : Number.isFinite(beliefs.entropy)
                    ? `${beliefs.entropy.toFixed(2)}`
                    : '—'}
              </span>
              <span className="text-[9px] uppercase tracking-wider text-secondary">
                {hoveredSlice ? 'share' : 'bits'}
              </span>
            </div>
          </div>

          <ul className="min-w-0 flex-1 space-y-1 text-[11px]" aria-hidden="true">
            {pieSlices.slice(0, 4).map((slice) => (
              <li
                key={slice.name}
                onMouseEnter={() => setHoveredName(slice.name)}
                onMouseLeave={() => setHoveredName(null)}
                className="flex items-center gap-1.5 rounded px-1 py-0.5 transition hover:bg-surface"
              >
                <span
                  className="h-2 w-2 shrink-0 rounded-full"
                  style={{ backgroundColor: slice.color }}
                />
                <span className="truncate text-primary">{slice.name}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="mt-3.5 space-y-2.5">
        {items.map((item, idx) => {
          if (!Number.isFinite(item.belief)) return null;
          const pct = Math.max(0, Math.min(1, item.belief)) * 100;
          const isLead = idx === 0 && !item.isOther;
          const prev = !item.isOther ? prevMap.get(item.part_name) : null;
          const diffPct = prev && Number.isFinite(prev.belief) ? (item.belief - prev.belief) * 100 : null;
          const rankShift = prev ? prev.rank - item.rank : null;

          return (
            <div
              key={item.key}
              onMouseEnter={() => setHoveredName(item.part_name)}
              onMouseLeave={() => setHoveredName(null)}
              className={`rounded-lg px-2 py-1 transition-colors ${
                hoveredName === item.part_name ? 'bg-accent/5' : ''
              }`}
            >
              <div className="flex items-baseline justify-between gap-2 text-xs">
                <div className="flex min-w-0 items-center gap-1.5">
                  {!item.isOther && (
                    <span className="font-mono text-[10px] text-secondary">#{item.rank}</span>
                  )}
                  <span className={`truncate ${item.isOther ? 'text-secondary' : 'font-medium text-primary'}`}>
                    {item.part_name}
                  </span>
                  {rankShift !== null && rankShift !== 0 && (
                    <span
                      className={`font-mono text-[10px] ${
                        rankShift > 0
                          ? 'text-emerald-700 dark:text-emerald-400'
                          : 'text-amber-700 dark:text-amber-400'
                      }`}
                    >
                      {rankShift > 0 ? `▲${rankShift}` : `▼${Math.abs(rankShift)}`}
                    </span>
                  )}
                </div>

                <div className="flex shrink-0 items-baseline gap-1.5 font-mono tabular-nums">
                  {diffPct !== null && Math.abs(diffPct) >= 0.05 && (
                    <span
                      className={`text-[10px] ${
                        diffPct > 0
                          ? 'text-emerald-700 dark:text-emerald-400'
                          : 'text-amber-700 dark:text-amber-400'
                      }`}
                    >
                      {diffPct > 0 ? '+' : ''}
                      {diffPct.toFixed(1)}%
                    </span>
                  )}
                  <span className={isLead ? 'font-semibold text-accent' : 'text-primary'}>
                    {(item.belief * 100).toFixed(1)}%
                  </span>
                </div>
              </div>
              <div
                role="meter"
                aria-label={item.part_name}
                aria-valuemin={0}
                aria-valuemax={1}
                aria-valuenow={item.belief}
                aria-valuetext={`${(item.belief * 100).toFixed(1)}% relative support`}
                className="mt-1 h-1.5 overflow-hidden rounded-full bg-page"
              >
                <div
                  className={`h-full rounded-full transition-[width] duration-500 ease-out motion-reduce:transition-none ${
                    item.isOther
                      ? 'bg-secondary/45'
                      : isLead
                        ? 'bg-accent'
                        : 'bg-sky-500/80'
                  }`}
                  style={{ width: `${pct}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>

      {hasMore && (
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className="mt-2 text-xs font-medium text-accent hover:underline"
        >
          {expanded ? 'Show top 6 candidates' : `Show all ${named.length} candidates`}
        </button>
      )}

      {Number.isFinite(beliefs.entropy) && (
        <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-theme pt-2.5 text-[11px] text-secondary">
          <span>
            Uncertainty: {beliefs.entropy.toFixed(2)} bits, including other.
          </span>
          {entropyDelta !== null && Math.abs(entropyDelta) >= 0.01 && (
            <span
              className={`font-mono ${
                entropyDelta < 0
                  ? 'text-emerald-700 dark:text-emerald-400'
                  : 'text-amber-700 dark:text-amber-400'
              }`}
            >
              {entropyDelta < 0 ? '' : '+'}
              {entropyDelta.toFixed(2)} bits vs prev
            </span>
          )}
        </div>
      )}
    </section>
  );
}

export function QuestionCard({ question, disabled, onAnswer }) {
  if (!question) return null;
  return (
    <QuestionForm
      key={question.id || question.attribute}
      question={question}
      disabled={disabled}
      onAnswer={onAnswer}
    />
  );
}

function QuestionForm({ question, disabled, onAnswer }) {
  const [value, setValue] = useState('');
  const options = question.options || [];

  const handleSubmit = (event) => {
    event.preventDefault();
    if (options.some((option) => option.value === value) || value === 'not_sure') {
      onAnswer({
        attribute: question.attribute,
        value,
        ...(question.id ? { question_id: question.id } : {}),
      });
    }
  };

  return (
    <form className="halite-card border-accent/50 bg-accent/5 p-4 sm:p-5" onSubmit={handleSubmit}>
      <fieldset disabled={disabled} className="space-y-3.5">
        <div>
          <p className="eyebrow">Expected information gain follow-up</p>
          <legend className="mt-1 font-brand text-base text-primary sm:text-lg">{question.text}</legend>
          {question.reason && (
            <p className="mt-2 rounded-lg border border-accent/25 bg-surface px-3 py-2 text-xs text-secondary">
              <span className="font-medium text-primary">Why this question:</span> {question.reason}
            </p>
          )}
        </div>

        <div className="grid gap-2 sm:grid-cols-2" role="group" aria-label="Quick answer options">
          {options.map((option) => {
            const active = value === option.value;
            return (
              <button
                key={option.value}
                type="button"
                aria-pressed={active}
                onClick={() => setValue(option.value)}
                className={`rounded-xl border px-3 py-2 text-left text-xs font-medium transition ${
                  active
                    ? 'border-accent bg-accent text-white dark:text-black'
                    : 'border-theme bg-surface text-primary hover:border-accent'
                }`}
              >
                {option.label || option.value}
              </button>
            );
          })}
          <button
            type="button"
            aria-pressed={value === 'not_sure'}
            onClick={() => setValue('not_sure')}
            className={`rounded-xl border px-3 py-2 text-left text-xs font-medium transition ${
              value === 'not_sure'
                ? 'border-accent bg-accent text-white dark:text-black'
                : 'border-theme bg-surface text-secondary hover:border-accent hover:text-primary'
            }`}
          >
            Not sure
          </button>
        </div>

        <div className="grid gap-3 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-end">
          <div>
            <label className="halite-label" htmlFor="investigation-answer">
              Your answer
            </label>
            <select
              id="investigation-answer"
              className="halite-input"
              value={value}
              onChange={(event) => setValue(event.target.value)}
              required
            >
              <option value="">Choose an answer</option>
              {options.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label || option.value}
                </option>
              ))}
              <option value="not_sure">Not sure</option>
            </select>
          </div>
          <button className="halite-btn-primary disabled:opacity-50" disabled={!value || disabled}>
            Submit answer
          </button>
        </div>
      </fieldset>
    </form>
  );
}

const LEVEL_DOT = {
  supported: 'bg-emerald-500',
  weak: 'bg-amber-500',
  unsupported: 'bg-red-500',
  uncited: 'bg-slate-400',
  unrated: 'bg-secondary/50',
};

const LEVEL_TEXT = {
  supported: 'text-emerald-600 dark:text-emerald-400',
  weak: 'text-amber-600 dark:text-amber-400',
  unsupported: 'text-red-600 dark:text-red-400',
  uncited: 'text-secondary',
  unrated: 'text-secondary',
};

export const GroundedReply = memo(GroundedReplyImpl);
function GroundedReplyImpl({ reply, grounding, onCitationFocus, onSentenceFocus }) {
  if (!grounding?.sentences?.length) {
    return (
      <div className="space-y-2 text-sm leading-relaxed text-primary">
        {reply ? (
          <CopilotMarkdown>{reply}</CopilotMarkdown>
        ) : (
          <p className="text-sm text-secondary">No written explanation was returned.</p>
        )}
        <p className="text-[11px] text-secondary">Sentence support has not been checked for this reply.</p>
      </div>
    );
  }

  const supported = grounding.sentences.filter((s) => s.level === 'supported').length;
  const total = grounding.sentences.length;
  const pending =
    grounding.status === 'thresholds_pending' || grounding.status === 'fallback_thresholds_pending';

  return (
    <section aria-label="Checked explanation" className="space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] text-secondary">
        <span>
          {pending
            ? 'Sentence ratings await validation'
            : `${supported} of ${total} sentences supported`}{' '}
          · {grounding.checked_with}
        </span>
        {!pending && total > 0 && (
          <div className="flex items-center gap-2">
            <div className="h-1 w-16 overflow-hidden rounded-full bg-page" aria-hidden="true">
              <div
                className="h-full bg-emerald-500 transition-[width] duration-500"
                style={{ width: `${Math.round((supported / total) * 100)}%` }}
              />
            </div>
            <span className="font-mono">{Math.round((supported / total) * 100)}%</span>
          </div>
        )}
      </div>

      {grounding.configuration?.status === 'experimental' && (
        <p className="text-[11px] text-amber-700 dark:text-amber-400">
          Experimental sentence ratings — settings have not been accepted.
        </p>
      )}

      <div className="space-y-1.5">
        {grounding.sentences.map((sentence, index) => {
          const focus = (id) => {
            onCitationFocus?.(id || null);
            onSentenceFocus?.(id || null, sentence);
          };
          const focusSentence = () =>
            focus(sentence.best_record_id || sentence.valid_citations?.[0] || sentence.citations?.[0]);

          return (
            <div
              key={index}
              className="group -mx-2 rounded-lg px-2.5 py-1.5 text-sm leading-relaxed text-primary transition-colors hover:bg-surface/80"
              onMouseEnter={focusSentence}
              onFocusCapture={focusSentence}
            >
              <div className={sentence.level === 'unsupported' ? 'opacity-60' : ''}>
                <CopilotMarkdown>{sentence.text}</CopilotMarkdown>
              </div>
              <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[11px]">
                <span
                  tabIndex={0}
                  title={sentence.reason || `Sentence check: ${sentence.level}`}
                  aria-label={`Sentence check: ${sentence.level}. ${sentence.reason || ''}`}
                  className={`inline-flex items-center gap-1 rounded-full border border-theme/80 px-2 py-0.5 ${
                    LEVEL_TEXT[sentence.level] || 'text-secondary'
                  }`}
                >
                  <span
                    aria-hidden="true"
                    className={`h-1.5 w-1.5 rounded-full ${LEVEL_DOT[sentence.level] || LEVEL_DOT.unrated}`}
                  />
                  {sentence.level}
                  {sentence.acceptable_uncited ? ' · allowed template' : ''}
                </span>
                {(sentence.citations || []).map((id) => (
                  <button
                    type="button"
                    key={id}
                    className="rounded bg-accent/10 px-1.5 py-0.5 font-mono text-[11px] text-accent transition hover:bg-accent hover:text-black break-all"
                    onMouseEnter={() => focus(id)}
                    onFocus={() => focus(id)}
                    onClick={() => focus(id)}
                  >
                    {id}
                  </button>
                ))}
              </div>
            </div>
          );
        })}
      </div>
    </section>
  );
}
