import { Bar, BarChart, CartesianGrid, Tooltip, XAxis, YAxis } from 'recharts';
import { Card } from '../../../components/ui';
import { RESEARCH_COLOURS } from '../../../components/ui/ResearchChart';
import { captionFor, count, TOP_CHAPTERS } from './format';

const AXIS = { fill: 'currentColor', fontSize: 12 };

export function MonthChart({ data }) {
  const rows = data.by_month || [];
  const dated = data.n_records - data.records_without_date;
  return (
    <Card title="Faults by month">
      <p className="text-sm text-secondary">{captionFor(data)}</p>
      <p className="text-sm text-secondary">
        {count(dated)} records with a date shown; {count(data.records_without_date)} without a date left out.
      </p>
      <div className="mt-4 min-w-0 text-secondary" role="img" aria-label={`Bar chart of records per month, ${rows.length} months`}>
        <BarChart responsive data={rows} style={{ width: '100%', height: 260 }} margin={{ top: 8, right: 16, bottom: 8, left: 0 }}>
          <CartesianGrid strokeDasharray="3 3" opacity={0.3} />
          <XAxis dataKey="month" tick={AXIS} minTickGap={24} />
          <YAxis allowDecimals={false} tick={AXIS} width={40} />
          <Tooltip />
          <Bar dataKey="count" name="Records" fill={RESEARCH_COLOURS.ours} isAnimationActive={false} />
        </BarChart>
      </div>
    </Card>
  );
}

export function ChapterChart({ data }) {
  const all = data.by_ata_chapter || [];
  const rows = all.slice(0, TOP_CHAPTERS).map((row) => ({ ...row, name: row.chapter === 'unknown' ? 'unknown' : `ATA ${row.chapter}` }));
  const more = all.length - rows.length;
  const unknown = all.find((row) => row.chapter === 'unknown');
  return (
    <Card title="Faults by ATA chapter">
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
          <Tooltip />
          <Bar dataKey="count" name="Records" fill={RESEARCH_COLOURS.baseline} isAnimationActive={false} />
        </BarChart>
      </div>
    </Card>
  );
}
