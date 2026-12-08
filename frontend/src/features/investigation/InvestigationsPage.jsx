import { useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  BeakerIcon,
  BoltIcon,
  MagnifyingGlassIcon,
  PlusIcon,
  SparklesIcon,
} from '@heroicons/react/24/outline';
import { Badge, PageHeader, Skeleton } from '../../components/ui';
import { healthAPI } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { sessionsAPI } from './api';
import { clearLegacyInvestigations } from './privacy';
import { ErrorCard, investigationError } from './feedback';
import { SHOWCASE_SCENARIOS } from './scenarios';
import {
  clearQueryCache,
  dedupeInFlight,
  deleteCached,
  getCached,
  invalidateScopePrefix,
  setCached,
  userScopeKey,
} from './queryCache';

const ASSETS_TTL_MS = 120_000;
const SUMMARY_TTL_MS = 60_000;

function formatTimestamp(value) {
  if (!value) return '';
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  return parsed.toLocaleString(undefined, {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function SessionOverviewStrip({ summary }) {
  if (!summary) return null;
  const open = summary.detail?.open ?? summary.stats?.find((s) => s.label === 'Open investigations')?.value;
  const closed = summary.detail?.closed ?? summary.stats?.find((s) => s.label === 'Closed investigations')?.value;
  const turns = summary.detail?.turns;
  const withOutcome = summary.detail?.with_outcome;
  if (open == null && closed == null) return null;

  const cards = [
    { label: 'Open sessions', value: open ?? 0, hint: 'Active fault investigations', tint: 'halite-tint-orange' },
    { label: 'Closed sessions', value: closed ?? 0, hint: 'Completed & archived', tint: 'halite-tint-emerald' },
  ];
  if (turns != null) {
    cards.push({ label: 'Turns saved', value: turns, hint: 'Replayable snapshots', tint: 'halite-tint-sky' });
  }
  if (withOutcome != null) {
    cards.push({ label: 'Recorded findings', value: withOutcome, hint: 'Labelled closed outcomes', tint: 'halite-tint-violet' });
  }

  return (
    <section aria-label="Session totals" className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      {cards.map((card) => (
        <div key={card.label} className={`halite-card ${card.tint} p-4`}>
          <p className="text-xs text-secondary">{card.label}</p>
          <p className="mt-1 font-brand text-2xl tabular-nums text-primary">{card.value}</p>
          <p className="mt-1 text-[11px] text-secondary">{card.hint}</p>
        </div>
      ))}
    </section>
  );
}

function InvestigationList({ user, status, mine, search }) {
  const navigate = useNavigate();
  const scope = userScopeKey(user);
  const alive = useRef(true);
  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  const warmAssets = getCached(scope, 'assets:200', ASSETS_TTL_MS);
  const [items, setItems] = useState([]);
  const [cursor, setCursor] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [assets, setAssets] = useState(() => (warmAssets.hit ? warmAssets.value : []));
  const [assetError, setAssetError] = useState(false);
  const [asset, setAsset] = useState('');
  const [title, setTitle] = useState('');
  const [creating, setCreating] = useState(false);
  const [chatLlmLive, setChatLlmLive] = useState(false);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    let active = true;
    Promise.resolve(healthAPI?.check?.())
      .then((res) => {
        if (active) setChatLlmLive(res?.data?.chat_llm_mode === 'live');
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    const abort = new AbortController();
    setLoading(true);
    setError(null);
    sessionsAPI
      .list({ status: status || undefined, mine, limit: 20 }, abort.signal)
      .then(({ data }) => {
        if (!abort.signal.aborted) {
          setItems(data.items);
          setCursor(data.next_cursor);
        }
      })
      .catch((err) => {
        if (!abort.signal.aborted) setError(investigationError(err));
      })
      .finally(() => {
        if (!abort.signal.aborted) setLoading(false);
      });
    return () => abort.abort();
  }, [status, mine, reload]);

  useEffect(() => {
    let active = true;
    dedupeInFlight(scope, 'assets:200', () =>
      sessionsAPI.assets().then(({ data }) => (Array.isArray(data) ? data : data?.items ?? [])),
    )
      .then((rows) => {
        if (!active) return;
        setAssets(rows);
        setAssetError(false);
        setCached(scope, 'assets:200', rows);
      })
      .catch(() => {
        if (active) {
          deleteCached(scope, 'assets:200');
          setAssets([]);
          setAssetError(true);
        }
      });
    return () => {
      active = false;
    };
  }, [scope]);

  useEffect(() => {
    clearLegacyInvestigations();
    return () => {
      clearLegacyInvestigations();
    };
  }, []);

  async function start(event) {
    event.preventDefault();
    if (creating) return;
    setCreating(true);
    setError(null);
    try {
      const { data } = await sessionsAPI.create({
        title: title.trim() || null,
        asset_id: asset || null,
      });
      invalidateScopePrefix(scope, 'home:');
      deleteCached(scope, 'sessions:summary');
      if (alive.current) navigate(`/app/investigations/${encodeURIComponent(data.id)}`);
    } catch (err) {
      if (alive.current) setError(investigationError(err));
    } finally {
      if (alive.current) setCreating(false);
    }
  }

  async function launchShowcase(scenario) {
    if (creating) return;
    setCreating(true);
    setError(null);
    const matched = assets.find(
      (item) => (item.tail_number || '').trim().toUpperCase() === scenario.tail.toUpperCase(),
    );
    try {
      const { data } = await sessionsAPI.create({
        title: scenario.title,
        asset_id: matched?.id || null,
      });
      invalidateScopePrefix(scope, 'home:');
      deleteCached(scope, 'sessions:summary');
      if (alive.current) {
        navigate(`/app/investigations/${encodeURIComponent(data.id)}`, {
          state: { showcaseScenario: scenario, instantMode: !chatLlmLive },
        });
      }
    } catch (err) {
      if (alive.current) setError(investigationError(err));
    } finally {
      if (alive.current) setCreating(false);
    }
  }

  async function more() {
    if (!cursor || loading) return;
    setLoading(true);
    setError(null);
    try {
      const { data } = await sessionsAPI.list({
        status: status || undefined,
        mine,
        cursor,
        limit: 20,
      });
      if (!alive.current) return;
      setItems((previous) => [
        ...previous,
        ...data.items.filter((item) => !previous.some((p) => p.id === item.id)),
      ]);
      setCursor(data.next_cursor);
    } catch (err) {
      if (alive.current) setError(investigationError(err));
    } finally {
      if (alive.current) setLoading(false);
    }
  }

  const visibleItems = useMemo(() => {
    const query = search.trim().toLowerCase();
    if (!query) return items;
    return items.filter((item) =>
      [item.title, item.asset_tail, item.outcome_part, item.outcome_note]
        .filter(Boolean)
        .some((field) => String(field).toLowerCase().includes(query)),
    );
  }, [items, search]);

  return (
    <div className="grid items-start gap-6 xl:grid-cols-[minmax(0,1fr)_23rem]">
      <section className="min-w-0 space-y-4" aria-label="Investigation history">
        <ErrorCard message={error} onRetry={() => setReload((n) => n + 1)} />

        {loading && items.length === 0 && (
          <div className="space-y-3">
            <p className="text-sm text-secondary" role="status">Loading investigations…</p>
            <Skeleton variant="card" lines={3} />
            <Skeleton variant="card" lines={3} />
          </div>
        )}

        {!loading && !error && items.length === 0 && (
          <div className="halite-card p-8 text-center">
            <MagnifyingGlassIcon className="mx-auto h-10 w-10 text-accent/40" aria-hidden="true" />
            <h2 className="mt-3 font-brand text-lg text-primary">No investigations in this view</h2>
            <p className="mt-1.5 text-sm text-secondary">
              Start an investigation or change the status filter.
            </p>
          </div>
        )}

        {search.trim() && cursor && !loading && (
          <p className="text-xs text-secondary">
            Showing matching loaded sessions; click &ldquo;Load more investigations&rdquo; to include older sessions.
          </p>
        )}

        {!loading && !error && items.length > 0 && visibleItems.length === 0 && (
          <div className="halite-card p-6 text-center">
            <p className="text-sm text-secondary">
              No loaded investigations match &ldquo;{search.trim()}&rdquo;.
            </p>
          </div>
        )}

        <ul className="space-y-3">
          {visibleItems.map((item) => {
            const isClosed = item.status === 'closed';
            const isForeign = item.user_id !== user.id;
            return (
              <li
                key={item.id}
                className={`halite-card min-w-0 border-l-[3px] p-4 transition hover:border-accent ${
                  isClosed ? 'border-l-emerald-500' : 'border-l-accent'
                }`}
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <Link
                        className="break-words font-brand text-lg text-primary hover:text-accent hover:underline"
                        to={`/app/investigations/${encodeURIComponent(item.id)}`}
                      >
                        {item.title}
                      </Link>
                      <Badge tone={isClosed ? 'success' : 'accent'}>{item.status}</Badge>
                      {isForeign && <Badge tone="neutral">Supervisor view</Badge>}
                    </div>

                    <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-secondary">
                      <span className="rounded border border-theme px-2 py-0.5 font-mono text-primary">
                        {item.asset_tail || 'All fleet'}
                      </span>
                      <span>
                        {item.turn_count} {item.turn_count === 1 ? 'turn' : 'turns'}
                      </span>
                      <time dateTime={item.created_at}>{formatTimestamp(item.created_at)}</time>
                    </div>
                  </div>

                  <Link
                    to={`/app/investigations/${encodeURIComponent(item.id)}`}
                    className="halite-btn-outline shrink-0 px-3 py-1.5 text-xs"
                  >
                    {isClosed ? 'Inspect case' : 'Resume'}
                  </Link>
                </div>

                {item.outcome_part && (
                  <div className="mt-3 rounded-lg border border-emerald-500/30 bg-emerald-500/5 px-3 py-2 text-xs text-primary">
                    Recorded finding: <span className="font-semibold">{item.outcome_part}</span>
                    {item.outcome_jasc ? (
                      <span className="ml-2 font-mono text-secondary">JASC {item.outcome_jasc}</span>
                    ) : null}
                  </div>
                )}
              </li>
            );
          })}
        </ul>

        {cursor && (
          <button
            type="button"
            className="halite-btn-outline disabled:opacity-50"
            disabled={loading}
            onClick={more}
          >
            {loading ? 'Loading…' : 'Load more investigations'}
          </button>
        )}
      </section>

      <aside className="space-y-4 xl:sticky xl:top-6">
        <form onSubmit={start} className="halite-card min-w-0 p-5">
          <div className="flex items-center gap-2 border-b border-theme pb-3">
            <PlusIcon className="h-5 w-5 text-accent" aria-hidden="true" />
            <h2 className="font-brand text-lg text-primary">Start an investigation</h2>
          </div>
          <fieldset disabled={creating} className="mt-4 space-y-4">
            <div>
              <label htmlFor="inv-title" className="halite-label">
                Investigation title (optional)
              </label>
              <input
                id="inv-title"
                className="halite-input"
                maxLength={160}
                placeholder="e.g. Nose gear sensor fault"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
            </div>
            <div>
              <label htmlFor="inv-aircraft" className="halite-label">
                Aircraft
              </label>
              <select
                id="inv-aircraft"
                aria-label="Aircraft"
                className="halite-input"
                value={asset}
                onChange={(e) => setAsset(e.target.value)}
              >
                <option value="">All fleet</option>
                {assets.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.tail_number}
                  </option>
                ))}
              </select>
            </div>
            {assetError && (
              <p role="status" className="text-sm text-secondary">
                Aircraft options could not be loaded. You can still start a fleet-wide investigation.
              </p>
            )}
            <button className="halite-btn-primary w-full disabled:opacity-50" disabled={creating}>
              {creating ? 'Creating…' : 'Create investigation'}
            </button>
          </fieldset>
          <p className="mt-3 text-xs text-secondary">
            Saved to your account. Your organisation’s supervisors can read your investigations.
          </p>
        </form>

        <section
          aria-label="Presentation showcase launcher"
          className="halite-card halite-tint-orange space-y-3 p-5"
        >
          <div className="flex items-center gap-2">
            <SparklesIcon className="h-4 w-4 text-accent" aria-hidden="true" />
            <p className="eyebrow">Presentation showcase</p>
          </div>
          <p className="text-xs leading-relaxed text-secondary">
            {chatLlmLive
              ? 'Launch a real FAA SDR aircraft investigation backed by live Gemini + Neo4j Knowledge Graph citations.'
              : 'Launch a real FAA SDR aircraft investigation pre-configured for Instant Graph Mode (<500 ms per turn, verified excerpts).'}
          </p>
          <div className="space-y-2">
            {SHOWCASE_SCENARIOS.map((scenario) => (
              <button
                key={scenario.id}
                type="button"
                disabled={creating}
                onClick={() => launchShowcase(scenario)}
                className="halite-card-interactive w-full rounded-xl border border-theme bg-surface p-3 text-left transition hover:border-accent disabled:opacity-50"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-brand text-sm text-primary">{scenario.shortLabel}</span>
                  <Badge tone="accent">{scenario.badge}</Badge>
                </div>
                <p className="mt-1 line-clamp-2 text-[11px] text-secondary">{scenario.symptom}</p>
              </button>
            ))}
          </div>
        </section>

        <div className="halite-card space-y-2.5 p-5 text-xs text-secondary">
          <p className="eyebrow">How sessions work</p>
          <p className="leading-relaxed">
            Every turn saves a replayable snapshot of ranked candidates, relative support bars,
            expected-information-gain follow-ups, and sentence-level citation checks.
          </p>
          <p className="leading-relaxed">
            Closing an investigation captures the confirmed part to improve future ground truth and
            unlocks a printable A4 case report.
          </p>
        </div>
      </aside>
    </div>
  );
}

export default function InvestigationsPage() {
  const { user } = useAuth();
  const scope = userScopeKey(user);
  const warmSummary = user ? getCached(scope, 'sessions:summary', SUMMARY_TTL_MS) : { hit: false };
  const [status, setStatus] = useState('');
  const [mine, setMine] = useState(true);
  const [search, setSearch] = useState('');
  const [summary, setSummary] = useState(() => (warmSummary.hit ? warmSummary.value : null));

  useEffect(() => {
    if (!user) {
      clearQueryCache();
      setSummary(null);
      return undefined;
    }
    const cached = getCached(scope, 'sessions:summary', SUMMARY_TTL_MS);
    setSummary(cached.hit ? cached.value : null);
    if (typeof sessionsAPI?.summary !== 'function') return undefined;
    let active = true;
    dedupeInFlight(scope, 'sessions:summary', () => sessionsAPI.summary())
      .then((res) => {
        if (active && res?.data) {
          setSummary(res.data);
          setCached(scope, 'sessions:summary', res.data);
        }
      })
      .catch(() => {
        if (active) {
          deleteCached(scope, 'sessions:summary');
          setSummary(null);
        }
      });
    return () => {
      active = false;
    };
  }, [user, scope]);

  if (!user) return <p className="p-6 text-primary">Sign in to view your investigations.</p>;

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mx-auto max-w-7xl space-y-6">
        <PageHeader
          title="Investigations"
          description="Resume your work, review the evidence, and record what was found."
        >
          <Link to="/app/investigations/experiments" className="halite-btn-outline">
            <BeakerIcon className="h-4 w-4" aria-hidden="true" />
            How Halite decides
          </Link>
          <Link to="/app/investigations/quick" className="halite-btn-outline">
            <BoltIcon className="h-4 w-4" aria-hidden="true" />
            Quick diagnosis
          </Link>
        </PageHeader>

        <SessionOverviewStrip summary={summary} />

        <div className="halite-card flex flex-wrap items-end gap-4 p-4">
          <div className="min-w-[12rem] flex-1">
            <label htmlFor="inv-search-filter" className="halite-label">
              Filter loaded sessions
            </label>
            <input
              id="inv-search-filter"
              type="search"
              className="halite-input"
              placeholder="Search title, tail number, or recorded finding…"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <div className="w-48">
            <label htmlFor="inv-status-filter" className="halite-label">
              Status
            </label>
            <select
              id="inv-status-filter"
              aria-label="Status"
              className="halite-input"
              value={status}
              onChange={(e) => setStatus(e.target.value)}
            >
              <option value="">All statuses</option>
              <option value="open">Open</option>
              <option value="closed">Closed</option>
            </select>
          </div>
          {['supervisor', 'admin'].includes(user.role) && (
            <label className="flex cursor-pointer items-center gap-2 pb-2.5 text-sm text-primary">
              <input
                type="checkbox"
                className="halite-checkbox"
                checked={mine}
                onChange={(e) => setMine(e.target.checked)}
              />
              Only my investigations
            </label>
          )}
        </div>

        <InvestigationList
          key={`${user.id}:${user.organization_id}:${status}:${mine}`}
          user={user}
          status={status}
          mine={mine}
          search={search}
        />
      </div>
    </div>
  );
}
