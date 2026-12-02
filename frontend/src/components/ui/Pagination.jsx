import Button from './Button';

function buildPageRange(current, totalPages) {
  if (totalPages <= 7) {
    return Array.from({ length: totalPages }, (_, i) => i + 1);
  }
  const pages = [1];
  const left = Math.max(2, current - 1);
  const right = Math.min(totalPages - 1, current + 1);
  if (left > 2) pages.push('ellipsis-left');
  for (let p = left; p <= right; p += 1) pages.push(p);
  if (right < totalPages - 1) pages.push('ellipsis-right');
  pages.push(totalPages);
  return pages;
}

export default function Pagination({
  page,
  pageSize,
  total,
  onPageChange,
  itemLabel = 'items',
  className = '',
}) {
  if (!total || total <= pageSize) return null;
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const safePage = Math.min(Math.max(1, page), totalPages);
  const start = (safePage - 1) * pageSize + 1;
  const end = Math.min(total, safePage * pageSize);
  const range = buildPageRange(safePage, totalPages);

  return (
    <nav
      aria-label={`Pagination for ${itemLabel}`}
      className={`flex flex-wrap items-center justify-between gap-3 pt-2 ${className}`.trim()}
    >
      <p className="text-xs text-secondary">
        Showing <span className="font-medium text-primary">{start}–{end}</span> of{' '}
        <span className="font-medium text-primary">{total}</span> {itemLabel}
      </p>
      <div className="flex flex-wrap items-center gap-1.5">
        <Button
          variant="ghost"
          size="sm"
          disabled={safePage <= 1}
          onClick={() => onPageChange(safePage - 1)}
          aria-label="Previous page"
        >
          Previous
        </Button>
        {range.map((entry) =>
          typeof entry === 'string' ? (
            <span key={entry} className="px-1.5 text-xs text-secondary" aria-hidden="true">
              …
            </span>
          ) : (
            <button
              key={entry}
              type="button"
              onClick={() => onPageChange(entry)}
              aria-label={`Page ${entry}`}
              aria-current={entry === safePage ? 'page' : undefined}
              className={`min-w-[2rem] rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
                entry === safePage
                  ? 'border-accent bg-accent text-black'
                  : 'border-theme text-secondary hover:border-accent hover:text-primary'
              }`}
            >
              {entry}
            </button>
          ),
        )}
        <Button
          variant="ghost"
          size="sm"
          disabled={safePage >= totalPages}
          onClick={() => onPageChange(safePage + 1)}
          aria-label="Next page"
        >
          Next
        </Button>
      </div>
    </nav>
  );
}
