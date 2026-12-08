import { Link } from 'react-router-dom';
import { Card, EmptyState } from '../../../components/ui';
import { captionFor, count } from './format';

export default function RepeatFaults({ data }) {
  const rows = data.repeat_faults || [];
  const total = data.repeat_faults_total ?? rows.length;
  if (!rows.length) {
    return (
      <EmptyState
        title="Repeat faults"
        body="No part failed 3 or more times on one aircraft within a year."
      />
    );
  }
  return (
    <Card title="Repeat faults (same part, same aircraft, within a year)" className="halite-tint-emerald">
      <p className="text-sm text-secondary">{captionFor(data)}</p>
      {total > rows.length && (
        <p className="text-sm text-secondary">Showing {count(rows.length)} of {count(total)}</p>
      )}
      <div className="mt-3 overflow-x-auto">
        <table className="w-full text-left text-sm text-primary">
          <caption className="sr-only">Repeat faults, largest count first</caption>
          <thead className="text-secondary">
            <tr>
              <th scope="col" className="py-2 pr-4">Tail number</th>
              <th scope="col" className="py-2 pr-4">Part</th>
              <th scope="col" className="py-2 pr-4">Count</th>
              <th scope="col" className="py-2 pr-4">First</th>
              <th scope="col" className="py-2 pr-4">Last</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={`${row.asset_id || row.tail_number}-${row.part_name}`} className="border-t border-black/10 dark:border-white/10">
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
                <td className="py-2 pr-4">{row.part_name}</td>
                <td className="py-2 pr-4">{count(row.count)}</td>
                <td className="py-2 pr-4">{row.first}</td>
                <td className="py-2 pr-4">{row.last}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}
