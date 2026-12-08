import React, { useEffect, useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { SparklesIcon } from '@heroicons/react/24/outline';
import { maintenanceAPI } from '../../api/client';
import { describeLoadError } from '../../utils/loadError';
import { EmptyState, ErrorCard, PageHeader, Pagination, Skeleton } from '../../components/ui';
import { useAuth } from '../../context/AuthContext';
import RegisterAircraft from './RegisterAircraft';
import { unwrapAssetsPage } from './assetsPage';

const ASSETS_PAGE_SIZE = 18;
const SHOWCASE_TAILS = [
  { tail: '813SK', tag: 'CRJ-900 · Doors & corrosion' },
  { tail: '508AE', tag: 'CRJ-700 · Seat track & trunnion' },
  { tail: '860NW', tag: 'A330-223 · Door 2L ECAM' },
];

function AssetCard({ asset }) {
  return (
    <NavLink
      to={`/app/asset-history/${asset.id}`}
      className="halite-card block p-4 transition hover:border-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
    >
      <div className="mb-2 flex items-start justify-between gap-2">
        <h2 className="font-brand text-lg text-primary">{asset.tail_number}</h2>
        <span
          aria-label={`${asset.record_count} service records`}
          className="flex h-5 min-w-5 items-center justify-center rounded-full bg-orange-100 px-1.5 text-xs font-semibold text-[#9A3412] ring-1 ring-orange-300 dark:bg-accent/20 dark:text-accent dark:ring-accent/40"
        >
          {asset.record_count}
        </span>
      </div>
      <div className="mb-2 font-sans text-sm text-secondary">
        {asset.make} {asset.model} {asset.serial_number ? `(SN: ${asset.serial_number})` : ''}
      </div>
      <div className="mt-auto font-sans text-xs text-secondary">ID: {asset.id}</div>
    </NavLink>
  );
}

function AssetList({ items, total, search }) {
  if (total === 0 && !search) {
    return (
      <EmptyState
        title="No assets yet"
        body="Aircraft and equipment appear here once maintenance records have been ingested."
      />
    );
  }
  if (items.length === 0) {
    return (
      <EmptyState
        title="No assets match your search"
        body={`Nothing matches "${search}". Try a different tail number.`}
      />
    );
  }
  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {items.map((asset) => (
        <AssetCard key={asset.id} asset={asset} />
      ))}
    </div>
  );
}

export default function Assets() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [sort, setSort] = useState('count');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const { hasRole } = useAuth();

  useEffect(() => {
    const timer = setTimeout(() => {
      const trimmed = search.trim();
      setDebouncedSearch((prev) => {
        if (prev !== trimmed) setPage(1);
        return trimmed;
      });
    }, 250);
    return () => clearTimeout(timer);
  }, [search]);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    const offset = (page - 1) * ASSETS_PAGE_SIZE;
    maintenanceAPI
      .assets({
        limit: ASSETS_PAGE_SIZE,
        offset,
        sort,
        ...(debouncedSearch ? { q: debouncedSearch } : {}),
      })
      .then((res) => {
        if (cancelled) return;
        const pageData = unwrapAssetsPage(res.data);
        setItems(pageData.items);
        setTotal(pageData.total);
      })
      .catch((err) => {
        if (cancelled) return;
        console.error(err);
        setError(describeLoadError(err));
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [attempt, page, debouncedSearch, sort]);

  const totalPages = Math.max(1, Math.ceil(total / ASSETS_PAGE_SIZE) || 1);
  const safePage = Math.min(page, totalPages);

  const featuredMatches = SHOWCASE_TAILS.map((s) => {
    const clean = (v) => String(v || '').toUpperCase().replace(/^N/, '');
    const hit = items.find((a) => clean(a.tail_number) === clean(s.tail));
    return { ...s, asset: hit || null };
  });

  let body;
  if (loading) {
    body = (
      <div>
        <p className="mb-3 text-sm text-secondary">Loading assets...</p>
        <Skeleton variant="card" lines={3} />
      </div>
    );
  } else if (error) {
    body = (
      <ErrorCard
        message={`Could not load assets. ${error.message}`}
        onRetry={() => setAttempt((n) => n + 1)}
      />
    );
  } else {
    body = (
      <div className="space-y-5">
        <AssetList items={items} total={total} search={debouncedSearch} />
        <Pagination
          page={safePage}
          pageSize={ASSETS_PAGE_SIZE}
          total={total}
          onPageChange={setPage}
          itemLabel="aircraft"
        />
      </div>
    );
  }

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mx-auto max-w-7xl space-y-5">
        <PageHeader
          title="Assets"
          description="Aircraft and equipment with recorded service history"
        />

        {featuredMatches.some((f) => f.asset) && (
          <section
            aria-label="Featured showcase aircraft"
            className="halite-card halite-tint-sky flex flex-wrap items-center gap-2.5 p-3.5"
          >
            <span className="inline-flex items-center gap-1.5 text-xs font-medium text-primary">
              <SparklesIcon className="h-4 w-4 text-accent-ink dark:text-accent" aria-hidden="true" />
              Showcase aircraft:
            </span>
            {featuredMatches.map((item) =>
              item.asset ? (
                <Link
                  key={item.tail}
                  to={`/app/asset-history/${item.asset.id}`}
                  className="rounded-lg border border-theme bg-surface px-2.5 py-1 text-xs font-medium text-primary transition hover:border-accent hover:text-accent-ink dark:hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
                >
                  <span className="font-mono font-semibold">{item.asset.tail_number}</span>{' '}
                  <span className="text-secondary">· {item.tag}</span>
                </Link>
              ) : null,
            )}
          </section>
        )}

        <div className="halite-card flex flex-wrap items-end gap-4 p-4">
          <div className="w-full sm:w-80">
            <label htmlFor="assets-search" className="halite-label">Search aircraft</label>
            <input
              id="assets-search"
              type="text"
              aria-label="Search assets by tail number"
              placeholder="Search by tail number..."
              className="halite-input"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <div className="w-full sm:w-56">
            <label htmlFor="assets-sort" className="halite-label">Sort order</label>
            <select
              id="assets-sort"
              aria-label="Sort assets"
              className="halite-input"
              value={sort}
              onChange={(e) => {
                setSort(e.target.value);
                setPage(1);
              }}
            >
              <option value="count">Sort by Record Count</option>
              <option value="tail">Sort by Tail Number</option>
            </select>
          </div>
        </div>

        {hasRole('supervisor', 'admin') && (
          <RegisterAircraft onRegistered={() => setAttempt((n) => n + 1)} />
        )}

        <div>{body}</div>
      </div>
    </div>
  );
}
