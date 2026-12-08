import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { MagnifyingGlassIcon, SparklesIcon } from '@heroicons/react/24/outline';
import { Badge, Button, Card, EmptyState, ErrorCard, PageHeader, Pagination, Skeleton } from '../../components/ui';
import { formatDate } from '../../utils/format';
import { describeLoadError } from '../../utils/loadError';
import { retrievalAPI } from './api';

const SEARCH_PAGE_SIZE = 10;

const MODES = [
  { id: 'hybrid_v2', label: 'Hybrid v2 (B7)', hint: 'Aviation abbreviations + canonical parts + graph association' },
  { id: 'hybrid_rrf', label: 'Hybrid · RRF (B5)', hint: 'Reciprocal rank fusion (B2 + B3)' },
  { id: 'bm25', label: 'Keyword · BM25 (B2)', hint: 'Okapi BM25 lexical scoring' },
  { id: 'dense', label: 'Semantic · Dense (B3)', hint: '384-d embedding cosine similarity' },
  { id: 'mid_heuristic', label: 'Heuristic (B1)', hint: 'Live graph history + fleet lexical' },
];

const SCOPES = [
  { id: 'all', label: 'All scopes' },
  { id: 'same_aircraft', label: 'This aircraft' },
  { id: 'same_model', label: 'Same type' },
  { id: 'fleet', label: 'Fleet' },
];

const SCOPE_LABELS = {
  same_aircraft: 'This aircraft',
  same_model: 'Same type',
  fleet: 'Fleet',
};

const SHOWCASE_SEARCHES = [
  {
    id: '813sk-door',
    label: '813SK · Door intercostal corrosion',
    tailHint: '813SK',
    query: 'PAX door surround intercostal corrosion near DD2 and DD4',
    mode: 'hybrid_v2',
  },
  {
    id: '508ae-seat',
    label: '508AE · Seat track & trunnion',
    tailHint: '508AE',
    query: 'cabin floor seat track corrosion flap trunnion actuator',
    mode: 'hybrid_v2',
  },
  {
    id: '860nw-ecam',
    label: '860NW · Door 2L ECAM / prox sensor',
    tailHint: '860NW',
    query: 'DOOR 2L ECAM indication proximity sensor out of rig',
    mode: 'hybrid_v2',
  },
  {
    id: 'fleet-abbr',
    label: 'Fleet · HYD SYS B INOP (Abbrev)',
    tailHint: '',
    query: 'HYD SYS B INOP XMTR pressure drop',
    mode: 'hybrid_v2',
  },
];

function matchAssetByHint(assets, hint) {
  if (!hint) return '';
  const clean = (s) => String(s || '').toUpperCase().replace(/^N/, '');
  const target = clean(hint);
  return assets.find((a) => clean(a.tail_number) === target)?.id || '';
}

function ScoreBar({ label, value, max = 1 }) {
  if (typeof value !== 'number' || !Number.isFinite(value)) return null;
  const pct = Math.max(0, Math.min(100, (value / max) * 100));
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-[11px] text-secondary">
        <span>{label}</span>
        <span className="font-mono text-primary">{value.toFixed(3)}</span>
      </div>
      <div
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={max}
        aria-valuenow={value}
        className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-zinc-800"
      >
        <div
          className="h-full rounded-full bg-accent transition-all"
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}

export default function EvidenceSearchPage() {
  const [assets, setAssets] = useState([]);
  const [assetsError, setAssetsError] = useState(null);
  const [query, setQuery] = useState('');
  const [assetId, setAssetId] = useState('');
  const [mode, setMode] = useState('hybrid_v2');
  const [scopeFilter, setScopeFilter] = useState('all');
  const [jascFilter, setJascFilter] = useState('');
  const [partFilter, setPartFilter] = useState('');

  const [submittedQuery, setSubmittedQuery] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);
  const searchAbortRef = useRef(null);

  useEffect(() => {
    const controller = new AbortController();
    retrievalAPI
      .assets(controller.signal)
      .then(({ data }) => {
        if (controller.signal.aborted) return;
        const items = Array.isArray(data) ? data : (data?.items ?? []);
        setAssets(items);
      })
      .catch((err) => {
        if (!controller.signal.aborted) setAssetsError(describeLoadError(err).message);
      });
    return () => {
      controller.abort();
      searchAbortRef.current?.abort();
    };
  }, []);

  const assetUuidByTail = useMemo(() => {
    const map = new Map();
    for (const a of assets) {
      if (a.tail_number && a.id) map.set(String(a.tail_number).toUpperCase(), a.id);
    }
    return map;
  }, [assets]);

  const executeSearch = useCallback(
    async ({
      targetQuery = query,
      targetMode = mode,
      targetScope = scopeFilter,
      targetAssetId = assetId,
    } = {}) => {
      const trimmed = targetQuery.trim();
      if (!trimmed) return;

      searchAbortRef.current?.abort();
      const controller = new AbortController();
      searchAbortRef.current = controller;

      setLoading(true);
      setError(null);
      setSubmittedQuery(trimmed);

      const filters = {};
      if (jascFilter.trim()) filters.jasc_code = jascFilter.trim();
      if (partFilter.trim()) filters.part_name = partFilter.trim();
      if (targetScope !== 'all') filters.scope = [targetScope];

      try {
        const { data } = await retrievalAPI.search(
          {
            query: trimmed,
            asset_id: targetAssetId || undefined,
            mode: targetMode,
            k: 50,
            ...(Object.keys(filters).length ? { filters } : {}),
          },
          controller.signal,
        );
        if (controller.signal.aborted) return;
        setPage(1);
        setResult(data);
      } catch (err) {
        if (controller.signal.aborted || err?.name === 'CanceledError') return;
        setError(describeLoadError(err).message);
      } finally {
        if (!controller.signal.aborted) setLoading(false);
      }
    },
    [assetId, jascFilter, mode, partFilter, query, scopeFilter],
  );

  const handleSubmit = (e) => {
    e.preventDefault();
    executeSearch();
  };

  const handleModeSwitch = (nextMode) => {
    setMode(nextMode);
    if (submittedQuery) {
      executeSearch({ targetQuery: submittedQuery, targetMode: nextMode, targetScope: scopeFilter });
    }
  };

  const handleScopeSwitch = (nextScope) => {
    setScopeFilter(nextScope);
    if (submittedQuery) {
      executeSearch({ targetQuery: submittedQuery, targetMode: mode, targetScope: nextScope });
    }
  };

  const runShowcase = (preset) => {
    const matchedAsset = matchAssetByHint(assets, preset.tailHint);
    setQuery(preset.query);
    setAssetId(matchedAsset);
    setMode(preset.mode);
    setScopeFilter('all');
    setJascFilter('');
    setPartFilter('');
    executeSearch({
      targetQuery: preset.query,
      targetMode: preset.mode,
      targetScope: 'all',
      targetAssetId: matchedAsset,
    });
  };

  const hits = useMemo(() => {
    const raw = result?.hits || [];
    if (scopeFilter === 'all') return raw;
    return raw.filter((h) => h.scope === scopeFilter);
  }, [result, scopeFilter]);

  const totalPages = Math.max(1, Math.ceil(hits.length / SEARCH_PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pagedHits = useMemo(
    () => hits.slice((safePage - 1) * SEARCH_PAGE_SIZE, safePage * SEARCH_PAGE_SIZE),
    [hits, safePage],
  );

  const hypotheses = result?.hypotheses || [];
  const maxHypScore = useMemo(
    () => Math.max(0.0001, ...hypotheses.map((h) => Number(h.score || 0))),
    [hypotheses],
  );

  const resolveAssetUuid = (hit) =>
    hit.asset_uuid || assetUuidByTail.get(String(hit.asset_key || '').toUpperCase()) || null;

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mx-auto max-w-7xl space-y-6">
        <PageHeader
          title="Evidence Search"
          description="Compare keyword, semantic, and hybrid retrieval across historical service records without calling a language model."
          actions={
            <Link to="/app/evaluation" className="halite-btn-outline">
              Open Evaluation Lab
            </Link>
          }
        />

        <section
          aria-label="Showcase search presets"
          className="halite-card halite-tint-orange p-4"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <SparklesIcon className="h-4 w-4 text-accent-ink dark:text-accent" aria-hidden="true" />
              <span className="eyebrow">Quick showcase scenarios (real FAA SDR records)</span>
            </div>
            {submittedQuery && (
              <Button
                size="sm"
                variant="outline"
                onClick={() => handleModeSwitch(mode === 'mid_heuristic' ? 'hybrid_v2' : 'mid_heuristic')}
              >
                {mode === 'mid_heuristic' ? 'Switch to Hybrid v2 (B7)' : 'Compare vs Mid Heuristic (B1)'}
              </Button>
            )}
          </div>
          <div className="mt-2.5 flex flex-wrap gap-2">
            {SHOWCASE_SEARCHES.map((preset) => (
              <button
                key={preset.id}
                type="button"
                onClick={() => runShowcase(preset)}
                className="rounded-lg border border-theme bg-surface px-3 py-1.5 text-xs font-medium text-primary transition hover:border-accent hover:text-accent-ink dark:hover:text-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
              >
                {preset.label}
              </button>
            ))}
          </div>
        </section>

        <form onSubmit={handleSubmit} className="halite-card space-y-4 p-5">
          <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_240px]">
            <div>
              <label htmlFor="evidence-query" className="eyebrow mb-1.5 block">
                Symptom or fault description
              </label>
              <div className="relative">
                <MagnifyingGlassIcon
                  className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary"
                  aria-hidden="true"
                />
                <input
                  id="evidence-query"
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="e.g. emergency exit light inoperative or hydraulic pump leak"
                  className="halite-input pl-9"
                />
              </div>
            </div>

            <div>
              <label htmlFor="evidence-aircraft" className="eyebrow mb-1.5 block">
                Aircraft (optional)
              </label>
              <select
                id="evidence-aircraft"
                value={assetId}
                onChange={(e) => setAssetId(e.target.value)}
                className="halite-input"
              >
                <option value="">All fleet</option>
                {assets.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.tail_number} ({a.record_count} rec)
                  </option>
                ))}
              </select>
              {assetsError && <p className="mt-1 text-xs text-amber-700 dark:text-amber-400">{assetsError}</p>}
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-4 border-t border-theme pt-4">
            <div className="space-y-1.5">
              <span className="eyebrow block">Retrieval mode</span>
              <div className="flex flex-wrap gap-2" role="group" aria-label="Retrieval mode">
                {MODES.map((m) => (
                  <Button
                    key={m.id}
                    variant={mode === m.id ? 'primary' : 'ghost'}
                    aria-pressed={mode === m.id}
                    onClick={() => handleModeSwitch(m.id)}
                    title={m.hint}
                  >
                    {m.label}
                  </Button>
                ))}
              </div>
            </div>

            <div className="space-y-1.5">
              <span className="eyebrow block">Scope</span>
              <div className="flex flex-wrap gap-2" role="group" aria-label="Evidence scope">
                {SCOPES.map((s) => (
                  <Button
                    key={s.id}
                    variant={scopeFilter === s.id ? 'primary' : 'outline'}
                    aria-pressed={scopeFilter === s.id}
                    onClick={() => handleScopeSwitch(s.id)}
                  >
                    {s.label}
                  </Button>
                ))}
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-end gap-3 border-t border-theme pt-4">
            <div className="w-36">
              <label htmlFor="filter-jasc" className="mb-1 block text-xs text-secondary">
                JASC prefix
              </label>
              <input
                id="filter-jasc"
                type="text"
                value={jascFilter}
                onChange={(e) => setJascFilter(e.target.value)}
                placeholder="e.g. 3350"
                className="halite-input py-1.5 text-xs"
              />
            </div>
            <div className="w-48">
              <label htmlFor="filter-part" className="mb-1 block text-xs text-secondary">
                Part filter
              </label>
              <input
                id="filter-part"
                type="text"
                value={partFilter}
                onChange={(e) => setPartFilter(e.target.value)}
                placeholder="e.g. PUMP"
                className="halite-input py-1.5 text-xs"
              />
            </div>
            <Button type="submit" variant="primary" disabled={!query.trim() || loading}>
              {loading ? 'Searching…' : 'Search evidence'}
            </Button>
          </div>
        </form>

        {loading && <Skeleton variant="card" lines={5} />}

        {!loading && error && (
          <ErrorCard
            message={`Search failed: ${error}`}
            onRetry={() => executeSearch()}
          />
        )}

        {!loading && !error && !result && (
          <EmptyState
            title="Search historical service evidence"
            body="Select a showcase scenario above or enter a symptom description to inspect matching records, per-signal score breakdowns, and supersession links."
          />
        )}

        {!loading && !error && result && (
          <div className="space-y-6">
            {(result.warnings || []).length > 0 && (
              <div
                role="status"
                className="halite-card border-amber-500/40 bg-amber-500/5 p-4 text-sm text-primary"
              >
                <p className="font-medium text-amber-700 dark:text-amber-400">Retrieval notice</p>
                <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-secondary">
                  {result.warnings.map((w) => (
                    <li key={w}>{w}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-secondary">
              <p>
                Active mode: <span className="font-mono font-medium text-primary">{result.mode}</span>
                {result.ranker_version && (
                  <>
                    {' '}
                    · <span className="font-mono">{result.ranker_version}</span>
                  </>
                )}
                {typeof result.took_ms === 'number' && <> · {result.took_ms.toFixed(1)} ms</>}
              </p>
              <p>
                Showing <span className="font-medium text-primary">{hits.length}</span> evidence record
                {hits.length === 1 ? '' : 's'}
              </p>
            </div>

            {hypotheses.length > 0 && (
              <Card
                title="Ranked part hypotheses"
                className="halite-tint-sky"
                actions={
                  <span className="text-xs text-secondary">
                    Relative ranking score (not a calibrated probability)
                  </span>
                }
              >
                <ol className="space-y-3">
                  {hypotheses.map((h) => {
                    const pct = Math.max(4, Math.min(100, ((Number(h.score || 0) / maxHypScore) * 100)));
                    return (
                      <li key={h.part_name} className="space-y-1 border-b border-theme pb-3 last:border-b-0 last:pb-0">
                        <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
                          <span className="font-medium text-primary">
                            {h.rank}. {h.part_name}
                          </span>
                          <span className="font-mono text-xs text-secondary">
                            score {Number(h.score ?? 0).toFixed(4)} · {h.evidence_count} case
                            {h.evidence_count === 1 ? '' : 's'} · {(h.sources || []).join(', ') || 'graph'}
                          </span>
                        </div>
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-zinc-800">
                          <div className="h-full rounded-full bg-accent" style={{ width: `${pct}%` }} />
                        </div>
                        {h.breakdown && (
                          <div className="flex flex-wrap gap-2 pt-1 font-mono text-[11px] text-secondary">
                            <span>BM25: {Number(h.breakdown.bm25 || 0).toFixed(3)}</span>
                            <span>· Dense: {Number(h.breakdown.dense || 0).toFixed(3)}</span>
                            {h.breakdown.assoc != null && (
                              <span>· Assoc: {Number(h.breakdown.assoc || 0).toFixed(3)}</span>
                            )}
                            <span>· Graph: {Number(h.breakdown.graph || 0).toFixed(3)}</span>
                            {Number(h.breakdown.validity_penalty || 0) > 0 && (
                              <span className="text-amber-700 dark:text-amber-400">
                                · Validity penalty: ×{h.breakdown.validity_penalty}
                              </span>
                            )}
                          </div>
                        )}
                      </li>
                    );
                  })}
                </ol>
              </Card>
            )}

            {hits.length === 0 ? (
              <EmptyState
                title="No matching records"
                body="No service records matched this query and filter combination. Try broadening the scope or clearing the JASC/part filters."
              />
            ) : (
              <section className="space-y-3" aria-label="Evidence results">
                {pagedHits.map((hit) => {
                  const uuid = resolveAssetUuid(hit);
                  const historyHref = uuid
                    ? `/app/asset-history/${encodeURIComponent(uuid)}#${encodeURIComponent(hit.record_id)}`
                    : null;
                  const correctedHref =
                    uuid && hit.superseded_by
                      ? `/app/asset-history/${encodeURIComponent(uuid)}#${encodeURIComponent(hit.superseded_by)}`
                      : null;

                  return (
                    <article
                      key={hit.record_id}
                      className={`halite-card p-4 ${
                        hit.is_superseded ? 'border-amber-500/40 bg-amber-50/70 dark:bg-amber-500/5' : ''
                      }`}
                    >
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="min-w-0 space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-mono text-sm font-semibold text-accent-ink dark:text-accent">
                              {hit.record_id}
                            </span>
                            <Badge tone={hit.scope === 'same_aircraft' ? 'accent' : hit.scope === 'same_model' ? 'info' : 'neutral'}>
                              {SCOPE_LABELS[hit.scope] || hit.scope}
                            </Badge>
                            {hit.is_superseded && <Badge tone="warning">Superseded</Badge>}
                          </div>
                          <p className="text-xs text-secondary">
                            Aircraft <span className="font-medium text-primary">{hit.asset_key || 'Unknown'}</span>
                            {' · '}
                            {formatDate(hit.occurred_at)}
                            {hit.part_name && (
                              <>
                                {' · '}Part <span className="text-primary">{hit.part_name}</span>
                              </>
                            )}
                            {hit.jasc_code && (
                              <>
                                {' · '}JASC <span className="font-mono text-primary">{hit.jasc_code}</span>
                              </>
                            )}
                          </p>
                        </div>

                        {historyHref && (
                          <Link to={historyHref} className="text-xs font-medium text-accent-ink dark:text-accent hover:underline">
                            Open in asset history →
                          </Link>
                        )}
                      </div>

                      {hit.text && (
                        <p className="mt-3 whitespace-pre-wrap text-sm text-primary">{hit.text}</p>
                      )}

                      {hit.is_superseded && (
                        <p className="mt-2 text-xs text-amber-800 dark:text-amber-400">
                          Superseded historical report
                          {hit.superseded_by && (
                            <>
                              {' — corrected by '}
                              {correctedHref ? (
                                <Link to={correctedHref} className="font-mono underline">
                                  {hit.superseded_by}
                                </Link>
                              ) : (
                                <span className="font-mono">{hit.superseded_by}</span>
                              )}
                            </>
                          )}
                          .
                        </p>
                      )}

                      {hit.scores && (
                        <div className="mt-4 grid gap-3 border-t border-theme pt-3 sm:grid-cols-2 lg:grid-cols-5">
                          <ScoreBar label="Combined" value={hit.scores.combined} />
                          {typeof hit.scores.bm25 === 'number' && hit.scores.bm25 > 0 ? (
                            <ScoreBar label="BM25" value={hit.scores.bm25} max={Math.max(10, hit.scores.bm25)} />
                          ) : (
                            <ScoreBar label="Part overlap" value={hit.scores.part_overlap} />
                          )}
                          <ScoreBar label="Text overlap" value={hit.scores.text_overlap} />
                          {typeof hit.scores.dense === 'number' && hit.scores.dense > 0 && (
                            <ScoreBar label="Dense cosine" value={hit.scores.dense} />
                          )}
                          <ScoreBar
                            label={typeof hit.scores.graph === 'number' && hit.scores.graph > 0 ? 'Graph scope' : 'Fleet match'}
                            value={typeof hit.scores.graph === 'number' && hit.scores.graph > 0 ? hit.scores.graph : hit.scores.fleet_match}
                          />
                        </div>
                      )}
                    </article>
                  );
                })}
                <Pagination
                  page={safePage}
                  pageSize={SEARCH_PAGE_SIZE}
                  total={hits.length}
                  onPageChange={setPage}
                  itemLabel="evidence records"
                />
              </section>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
