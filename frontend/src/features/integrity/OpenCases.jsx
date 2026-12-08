import { Link } from 'react-router-dom';
import { Badge, Button, Card, EmptyState, ErrorCard, PageHeader, Skeleton } from '../../components/ui';
import useOpenCases from './useOpenCases';

const FILTERS = [
  { value: 'open', label: 'Open' },
  { value: 'closed', label: 'Closed' },
  { value: 'all', label: 'All' },
];
const RULE = 'A case is open when a report promised a supplemental and none cites it yet.';

const day = (value) => (value ? String(value).slice(0, 10) : 'unknown');

function caption(data) {
  const { from, to } = data.date_range || {};
  const range = from && to ? ` · first reports ${from} to ${to}` : '';
  return `n=${data.total.toLocaleString('en-US')} cases shown${range}. ${RULE}`;
}

function CasesTable({ rows }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm text-primary">
        <caption className="sr-only">Fault cases, most recent activity first</caption>
        <thead className="text-secondary">
          <tr>
            <th scope="col" className="py-2 pr-4">Tail number</th>
            <th scope="col" className="py-2 pr-4">Status</th>
            <th scope="col" className="py-2 pr-4">First report</th>
            <th scope="col" className="py-2 pr-4">Waiting since</th>
            <th scope="col" className="py-2 pr-4">Reports</th>
            <th scope="col" className="py-2 pr-4">Waiting report</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr key={row.case_id} className="border-t border-black/10 dark:border-white/10">
              <td className="py-2 pr-4 font-mono">
                {row.asset_id ? (
                  <Link
                    to={`/app/asset-history/${encodeURIComponent(row.asset_id)}`}
                    className="font-medium text-accent-ink dark:text-accent hover:underline"
                  >
                    {row.tail_number}
                  </Link>
                ) : (
                  row.tail_number
                )}
              </td>
              <td className="py-2 pr-4">
                <Badge tone={row.status === 'open' ? 'warning' : 'success'}>
                  {row.status === 'open' ? 'Open' : 'Closed'}
                </Badge>
              </td>
              <td className="py-2 pr-4">{day(row.first_submitted)}</td>
              <td className="py-2 pr-4">{row.waiting_since ? day(row.waiting_since) : 'Not waiting'}</td>
              <td className="py-2 pr-4" title={(row.members || []).map((m) => m.record_id).join(', ')}>{row.member_count}</td>
              <td className="py-2 pr-4 font-mono text-xs">{row.waiting_record_id || 'None'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Body({ state }) {
  const { data, loading, error, reload, status } = state;
  if (loading) return <Skeleton variant="card" lines={6} />;
  if (error) return <ErrorCard message={error.message} onRetry={reload} />;
  if (data.items.length === 0) {
    return (
      <EmptyState
        title={status === 'open' ? 'No open cases' : 'No cases'}
        body="Cases are built from reports that cite each other. None match this filter."
      />
    );
  }
  return (
    <Card title="Fault cases" className="halite-tint-orange">
      <p role="note" className="text-sm text-secondary">{caption(data)}</p>
      <div className="mt-3"><CasesTable rows={data.items} /></div>
      {state.moreError && <p role="alert" className="mt-3 text-sm text-red-700 dark:text-red-400">{state.moreError.message}</p>}
      {data.next != null && (
        <div className="mt-3">
          <Button variant="outline" onClick={state.loadMore} loading={state.loadingMore}>Load more</Button>
        </div>
      )}
    </Card>
  );
}

export default function OpenCases() {
  const state = useOpenCases();
  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mx-auto max-w-7xl space-y-6">
        <PageHeader
          title="Open cases"
          description="A report and the corrections that cite it, grouped by following citation links."
        />
        <label className="inline-flex items-center gap-2 text-sm text-secondary">
          Status
          <select
            className="halite-input w-40 rounded-md border border-theme px-2.5 py-1.5 text-primary"
            value={state.status}
            onChange={(event) => state.setStatus(event.target.value)}
          >
            {FILTERS.map((f) => <option key={f.value} value={f.value}>{f.label}</option>)}
          </select>
        </label>
        <Body state={state} />
      </div>
    </div>
  );
}
