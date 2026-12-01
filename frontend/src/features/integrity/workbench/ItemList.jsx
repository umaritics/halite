import { Button } from '../../../components/ui';
import { labelText } from '../../../lib/reviewLabels';
import { scoreText } from './ReportCard';

export default function ItemList({ items, total, hasMore, loadingMore, moreError, selectedId, onSelect, onLoadMore }) {
  return (
    <div>
      <p className="mb-2 text-xs text-secondary" data-testid="queue-count">
        Showing {items.length} of {total} awaiting review
      </p>
      <ul className="space-y-1" aria-label="Records awaiting review">
        {items.map((item) => {
          const active = item.record_id === selectedId;
          return (
            <li key={item.record_id}>
              <button
                type="button"
                aria-current={active ? 'true' : undefined}
                data-record-id={item.record_id}
                onClick={() => onSelect(item.record_id)}
                className={[
                  'w-full rounded-md border px-3 py-2 text-left text-sm',
                  active ? 'border-accent bg-accent/10' : 'border-theme hover:border-accent',
                ].join(' ')}
              >
                <span className="block font-mono text-xs text-primary">{item.tail_number} · {item.record_id}</span>
                <span className="block text-primary">{item.part_name || 'No part named'}</span>
                <span className="block text-xs text-secondary">
                  {item.label ? labelText(item.label) : 'No label'} · {scoreText(item)}
                </span>
              </button>
            </li>
          );
        })}
      </ul>
      {moreError && (
        <p role="alert" className="mt-2 text-sm text-red-700 dark:text-red-400">
          Could not load more. {moreError.message}
        </p>
      )}
      {hasMore && (
        <Button variant="outline" size="sm" className="mt-3 w-full" onClick={onLoadMore} loading={loadingMore}>
          Load more
        </Button>
      )}
    </div>
  );
}
