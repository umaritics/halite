import { Bar, BarChart, Tooltip, XAxis, YAxis } from 'recharts';
import { Card, EmptyState } from '../../../components/ui';
import { RESEARCH_COLOURS } from '../../../components/ui/ResearchChart';
import { count, statByLabel } from './format';

const METHODS = [
  { label: 'Linked by citation', key: 'citation', colour: RESEARCH_COLOURS.control },
  { label: 'Linked automatically', key: 'automatic', colour: RESEARCH_COLOURS.ours },
  { label: 'Decided by reviewers', key: 'reviewers', colour: RESEARCH_COLOURS.accepted },
];

export default function MethodMix({ summary }) {
  const rows = METHODS.map((method) => ({ ...method, value: statByLabel(summary, method.label)?.value }))
    .filter((row) => typeof row.value === 'number');
  const total = rows.reduce((sum, row) => sum + row.value, 0);
  if (!rows.length || total === 0) {
    return <EmptyState title="How records were decided" body="No record has been linked or decided yet, so there is no mix to show." />;
  }
  const datum = Object.fromEntries([['name', 'Records'], ...rows.map((row) => [row.key, row.value])]);
  return (
    <Card title="How records were decided (links by citation or engine, and reviewer accepts and rejects)" className="halite-tint-sky">
      <p className="text-sm text-secondary">
        Live counts from the record graph (not a benchmark) · n={count(total)} records
      </p>
      <div className="mt-4 min-w-0" aria-hidden="true">
        <BarChart responsive data={[datum]} layout="vertical" style={{ width: '100%', height: 100 }} margin={{ top: 8, right: 16, bottom: 8, left: 8 }}>
          <XAxis type="number" tick={{ fill: 'currentColor', fontSize: 12 }} />
          <YAxis type="category" dataKey="name" hide />
          <Tooltip
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              return (
                <div className="halite-card space-y-1 p-2.5 text-xs text-primary shadow-lg">
                  {payload.map((entry) => (
                    <p key={entry.dataKey} className="flex items-center justify-between gap-3">
                      <span className="text-secondary">{entry.name}</span>
                      <span className="font-mono font-semibold">{count(entry.value)}</span>
                    </p>
                  ))}
                </div>
              );
            }}
          />
          {rows.map((row) => <Bar key={row.key} dataKey={row.key} name={row.label} stackId="mix" fill={row.colour} isAnimationActive={false} />)}
        </BarChart>
      </div>
      <ul className="mt-2 flex flex-wrap gap-4 text-sm text-primary" aria-label="Link method counts">
        {rows.map((row) => (
          <li key={row.key} className="flex items-center gap-2">
            <span aria-hidden="true" className="h-3 w-3 rounded-full" style={{ backgroundColor: row.colour }} />
            {row.label}: {count(row.value)}
          </li>
        ))}
      </ul>
    </Card>
  );
}
