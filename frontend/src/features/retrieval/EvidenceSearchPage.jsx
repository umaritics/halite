import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { MagnifyingGlassIcon } from '@heroicons/react/24/outline';
import { Badge, Button, Card, EmptyState, ErrorCard, PageHeader, Pagination, Skeleton } from '../../components/ui';
import { formatDate } from '../../utils/format';
import { describeLoadError } from '../../utils/loadError';
import { retrievalAPI } from './api';

const SEARCH_PAGE_SIZE = 10;

const MODES = [
  { id: 'mid_heuristic', label: 'Heuristic (B1)', hint: 'Live graph history + fleet lexical' },
  { id: 'bm25', label: 'Keyword · BM25 (B2)', hint: 'Okapi BM25 lexical scoring' },
  { id: 'dense', label: 'Semantic · Dense (B3)', hint: '384-d embedding cosine similarity' },
  { id: 'hybrid_rrf', label: 'Hybrid · RRF (B5)', hint: 'Reciprocal rank fusion (B2 + B3)' },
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

function ScoreBar({ label, value, max = 1 }) {
  if (typeof value !== 'number' || !Number.isFinite(value)) return null;
  const pct = Math.max(0, Math.min(100, (value / max) * 100));
  return (
    <div className="space-y-1">
      <div className="flex items-center justify-between text-[11px] text-secondary">
        <span>{label}</span>
        <span className="font-mono text-primary">{value.toFixed(3)}</span>
      </div>
      <div className="h-1.5 w-full overflow-hidden rounded-full bg-theme/20 bg-zinc-500/20">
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
  const [mode, setMode] = useState('hybrid_rrf');
  const [scopeFilter, setScopeFilter] = useState('all');
  const [jascFilter, setJascFilter] = useState('');
  const [partFilter, setPartFilter] = useState('');

  const [submittedQuery, setSubmittedQuery] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [result, setResult] = useState(null);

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
    return () => controller.abort();
  }, []);

  const assetUuidByTail = useMemo(() => {
    const map = new Map();
    for (const a of assets) {
      if (a.tail_number && a.id) map.set(String(a.tail_number).toUpperCase(), a.id);
    }
    return map;
  }, [assets]);

  const executeSearch = useCallback(
    async ({ targetQuery = query, targetMode = mode, targetScope = scopeFilter } = {}) => {
      const trimmed = targetQuery.trim();
      if (!trimmed) return;
      setLoading(true);
      setError(null);
      setSubmittedQuery(trimmed);

      const filters = {};
      if (jascFilter.trim()) filters.jasc_code = jascFilter.trim();
      if (partFilter.trim()) filters.part_name = partFilter.trim();
      if (targetScope !== 'all') filters.scope = [targetScope];

      try {
        const { data } = await retrievalAPI.search({
          query: trimmed,
          asset_id: assetId || undefined,
          mode: targetMode,
          k: 50,
          ...(Object.keys(filters).length ? { filters } : {}),
        });
        setPage(1);
        setResult(data);
      } catch (err) {
        setError(describeLoadError(err).message);
      } finally {
        setLoading(false);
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

        <form onSubmit={handleSubmit} className="halite-card space-y-4 p-5">
          <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_240px]">
            <div>
              <label htmlFor="evidence-query" className="eyebrow mb-1.5 block">
                Symptom or fault description
              </label>
              <div className="relative">
                <MagnifyingGlassIcon className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary" />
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
              {assetsError && <p className="mt-1 text-xs text-amber-500">{assetsError}</p>}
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
            body="Enter a symptom description and choose a retrieval mode to inspect matching records, per-signal score breakdowns, and supersession links."
          />
        )}

        {!loading && !error && result && (
          <div className="space-y-6">
            {(result.warnings || []).length > 0 && (
              <div
                role="status"
                className="halite-card border-amber-500/40 bg-amber-500/5 p-4 text-sm text-primary"
              >
                <p className="font-medium text-amber-500">Retrieval notice</p>
                <ul className="mt-1 list-disc space-y-1 pl-5 text-xs text-secondary">
                  {result.warnings.map((w) => (
                    <li key={w}>{w}</li>
                  ))}
                </ul>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-secondary">
              <p>
                Active mode: <span className="font-mono text-primary">{result.mode}</span>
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
                        <div className="h-1.5 w-full overflow-hidden rounded-full bg-zinc-500/20">
                          <div className="h-full rounded-full bg-accent" style={{ width: `${pct}%` }} />
                        </div>
                        {h.breakdown && (
                          <div className="flex flex-wrap gap-2 pt-1 font-mono text-[11px] text-secondary">
                            <span>BM25: {Number(h.breakdown.bm25 || 0).toFixed(3)}</span>
                            <span>· Dense: {Number(h.breakdown.dense || 0).toFixed(3)}</span>
                            <span>· Graph: {Number(h.breakdown.graph || 0).toFixed(3)}</span>
                            {Number(h.breakdown.validity_penalty || 0) > 0 && (
                              <span className="text-amber-500">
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
                        hit.is_superseded ? 'border-amber-500/40 bg-amber-500/5' : ''
                      }`}
                    >
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="min-w-0 space-y-1">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="font-mono text-sm font-semibold text-accent">
                              {hit.record_id}
                            </span>
                            <Badge tone={hit.scope === 'same_aircraft' ? 'accent' : 'neutral'}>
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
                          <Link to={historyHref} className="text-xs font-medium text-accent hover:underline">
                            Open in asset history →
                          </Link>
                        )}
                      </div>

                      {hit.text && (
                        <p className="mt-3 whitespace-pre-wrap text-sm text-primary">{hit.text}</p>
                      )}

                      {hit.is_superseded && (
                        <p className="mt-2 text-xs text-amber-500">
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
                        <div className="mt-4 grid gap-3 border-t border-theme pt-3 sm:grid-cols-4">
                          <ScoreBar label="Combined" value={hit.scores.combined} />
                          {typeof hit.scores.bm25 === 'number' && hit.scores.bm25 > 0 ? (
                            <ScoreBar label="BM25" value={hit.scores.bm25} max={Math.max(10, hit.scores.bm25)} />
                          ) : (
                            <ScoreBar label="Part overlap" value={hit.scores.part_overlap} />
                          )}
                          <ScoreBar label="Text overlap" value={hit.scores.text_overlap} />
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
