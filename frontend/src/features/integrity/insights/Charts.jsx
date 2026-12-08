import { Bar, BarChart, CartesianGrid, Tooltip, XAxis, YAxis } from 'recharts';
import { Card, EmptyState } from '../../../components/ui';
import { RESEARCH_COLOURS } from '../../../components/ui/ResearchChart';
import { captionFor, count, TOP_CHAPTERS } from './format';

const AXIS = { fill: 'currentColor', fontSize: 12 };

function ChartTooltip({ active, payload, labelKey }) {
  const row = payload?.[0]?.payload;
  if (!active || !row) return null;
  return (
    <div className="halite-card px-3 py-2 text-xs text-primary shadow-lg">
      <p className="font-mono font-medium">{row[labelKey]}</p>
      <p className="font-semibold text-accent-ink dark:text-accent">{count(row.count)} records</p>
    </div>
  );
}

export function MonthChart({ data }) {
  const rows = data.by_month || [];
  const dated = data.n_records - data.records_without_date;
  if (!rows.length) {
    return <EmptyState title="Faults by month" body="No dated service records are available for the monthly chart." />;
  }
  return (
    <Card title="Faults by month" className="halite-tint-orange">
      <p className="text-sm text-secondary">{captionFor(data)}</p>
      <p className="text-sm text-secondary">
        {count(dated)} records with a date shown; {count(data.records_without_date)} without a date left out.
      </p>
      <div className="mt-4 min-w-0 text-secondary" role="img" aria-label={`Bar chart of records per month, ${rows.length} months`}>
        <BarChart responsive data={rows} style={{ width: '100%', height: 260 }} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
          <XAxis dataKey="month" tick={AXIS} minTickGap={24} />
          <YAxis allowDecimals={false} tick={AXIS} width={40} />
          <Tooltip content={<ChartTooltip labelKey="month" />} />
          <Bar dataKey="count" name="Records" fill={RESEARCH_COLOURS.ours} isAnimationActive={false} />
        </BarChart>
      </div>
    </Card>
  );
}

export function ChapterChart({ data }) {
  const all = data.by_ata_chapter || [];
  const rows = all.slice(0, TOP_CHAPTERS).map((row) => ({ ...row, name: row.chapter === 'unknown' ? 'unknown' : `ATA ${row.chapter}` }));
  if (!rows.length) {
    return <EmptyState title="Faults by ATA chapter" body="No ATA chapter counts are available yet." />;
  }
  const more = all.length - rows.length;
  const unknown = all.find((row) => row.chapter === 'unknown');
  return (
    <Card title="Faults by ATA chapter" className="halite-tint-sky">
      <p className="text-sm text-secondary">{captionFor(data)}</p>
      <p className="text-sm text-secondary">
        Top {rows.length} chapters{more > 0 ? ` and ${count(more)} more` : ''}
        {unknown ? `; ${count(unknown.count)} records have no usable JASC code (shown as unknown)` : ''}.
      </p>
      <div className="mt-4 min-w-0 text-secondary" role="img" aria-label={`Horizontal bar chart of records per ATA chapter, top ${rows.length}`}>
        <BarChart responsive data={rows} layout="vertical" style={{ width: '100%', height: Math.max(120, rows.length * 28 + 40) }} margin={{ top: 8, right: 16, bottom: 8, left: 8 }}>
          <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
          <XAxis type="number" allowDecimals={false} tick={AXIS} />
          <YAxis type="category" dataKey="name" tick={AXIS} width={72} interval={0} />
          <Tooltip content={<ChartTooltip labelKey="name" />} />
          <Bar dataKey="count" name="Records" fill={RESEARCH_COLOURS.baseline} isAnimationActive={false} />
        </BarChart>
      </div>
    </Card>
  );
}
