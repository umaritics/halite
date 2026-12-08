import { lazy, Suspense, useCallback, useEffect, useMemo, useState } from 'react';
import { MagnifyingGlassIcon, ArrowPathIcon, TableCellsIcon, CubeIcon } from '@heroicons/react/24/outline';
import { Button, EmptyState, ErrorBoundary, ErrorCard, PageHeader, Skeleton } from '../../components/ui';
import { maintenanceAPI } from '../../api/client';
import { unwrapAssetsPage } from '../assets/assetsPage';
import GalaxyLoading from './GalaxyLoading';
import GraphFallback from './GraphFallback';
import { useGraph } from './useGraph';
import { hasWebGL } from './webgl';
import {
  EDGE_MEANING,
  MAINT_LABELS,
  TAXONOMY_EDGE_MEANING,
  TAXONOMY_LABELS,
  countBy,
  focusAircraft,
  maintenanceGraph,
} from './graphScope';

/** Dense aircraft (e.g. 813SK ≈ 153 records) must fit with room for parts/systems. */
export const ASSET_GRAPH_LIMIT = 500;
/** Full-fleet “galaxy” view — intentionally heavy; shown only when user opts in. */
export const GALAXY_GRAPH_LIMIT = 3000;
/** @deprecated alias — single-aircraft subgraph cap. */
export const MAINT_GRAPH_LIMIT = ASSET_GRAPH_LIMIT;

const DENSE_EDGE_COUNT = 1500;

const GraphViewer = lazy(() =>
  import('./GraphViewer').then((mod) => ({ default: mod.default })),
);
const GraphSidePanel = lazy(() =>
  import('./GraphViewer').then((mod) => ({ default: mod.GraphSidePanel })),
);

const EDGE_SWATCH = {
  ABOUT: '#E8650A',
  PRECEDED_BY: '#E8650A',
  SUPERSEDES: '#D97706',
  INVOLVES: '#0284C7',
  CONCERNS: '#7C3AED',
};
const NO_WEBGL_REASON =
  "The 3D graph needs WebGL, which this browser isn't providing. The same stored nodes and edges are listed below.";
const VIEWER_FAILED_REASON = 'The 3D graph could not be drawn. The same stored nodes and edges are listed below.';
const TABLE_MODE_REASON = 'Accessible table view of the currently filtered graph nodes and edges.';

const GUIDED_VIEWS = [
  { id: '813SK', label: '813SK · CRJ-900' },
  { id: '508AE', label: '508AE · CRJ-700' },
  { id: '860NW', label: '860NW · A330-223' },
  { id: 'galaxy', label: 'Whole fleet galaxy' },
];

export default function Graph() {
  const [showPartsSystems, setShowPartsSystems] = useState(false);
  const [selectedNode, setSelectedNode] = useState(null);
  const [search, setSearch] = useState('');
  const [viewMode, setViewMode] = useState('3d');
  const [typeFilters, setTypeFilters] = useState(() =>
    Object.fromEntries([...MAINT_LABELS, ...TAXONOMY_LABELS].map((t) => [t, true])),
  );
  // undefined = pick busiest after assets load; '' = full-fleet galaxy.
  const [chosenTail, setChosenTail] = useState(undefined);
  const [aircraft, setAircraft] = useState([]);
  const [assetsError, setAssetsError] = useState(null);
  const [assetsLoading, setAssetsLoading] = useState(true);
  const [assetsAttempt, setAssetsAttempt] = useState(0);
  const webgl = useMemo(() => hasWebGL(), []);

  useEffect(() => {
    let cancelled = false;
    setAssetsLoading(true);
    maintenanceAPI
      .assets({ limit: 200, sort: 'count' })
      .then((res) => {
        if (cancelled) return;
        const page = unwrapAssetsPage(res.data);
        setAircraft(
          page.items.map((a) => ({
            tail: a.tail_number,
            id: a.id,
            records: a.record_count || 0,
            corrections: a.corrections || 0,
          })),
        );
        setAssetsError(null);
      })
      .catch((err) => {
        if (!cancelled) setAssetsError(err?.message || 'Could not load aircraft list');
      })
      .finally(() => {
        if (!cancelled) setAssetsLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [assetsAttempt]);

  const isGalaxy = chosenTail === '';
  const tail = chosenTail === undefined ? aircraft[0]?.tail ?? '' : chosenTail;
  const selectedAssetId = useMemo(() => {
    if (isGalaxy || !tail) return null;
    return aircraft.find((a) => a.tail === tail)?.id ?? null;
  }, [aircraft, tail, isGalaxy]);
  const include = showPartsSystems ? 'parts,systems' : undefined;

  const { data, loading, error, refetch } = useGraph({
    assetId: isGalaxy ? null : selectedAssetId,
    include,
    view: isGalaxy ? 'fleet' : 'cluster',
    limit: isGalaxy ? GALAXY_GRAPH_LIMIT : ASSET_GRAPH_LIMIT,
    enabled: !assetsLoading && (isGalaxy || Boolean(selectedAssetId)),
  });

  const handleRetry = useCallback(() => {
    if (assetsError) {
      setAssetsAttempt((n) => n + 1);
    } else {
      refetch();
    }
  }, [assetsError, refetch]);

  const activeData = data;

  const visibleLabels = useMemo(
    () => (showPartsSystems ? [...MAINT_LABELS, ...TAXONOMY_LABELS] : MAINT_LABELS),
    [showPartsSystems],
  );
  const visibleEdgeMeaning = useMemo(
    () => (showPartsSystems ? { ...EDGE_MEANING, ...TAXONOMY_EDGE_MEANING } : EDGE_MEANING),
    [showPartsSystems],
  );

  const scoped = useMemo(() => {
    const full = maintenanceGraph(activeData, showPartsSystems);
    if (isGalaxy) return full;
    if (!selectedAssetId) return full;
    if (activeData?.meta?.view === 'asset') return full;
    return focusAircraft(full, tail, showPartsSystems);
  }, [activeData, showPartsSystems, selectedAssetId, tail, isGalaxy]);

  const nodeCounts = useMemo(() => countBy(scoped.nodes, (n) => n.label), [scoped]);
  const edgeCounts = useMemo(() => countBy(scoped.edges, (e) => e.type), [scoped]);
  const assetIdByTail = useMemo(() => new Map(aircraft.map((a) => [a.tail, a.id])), [aircraft]);
  const hitCap = Boolean(activeData?.meta?.truncated);
  const dense = isGalaxy && scoped.edges.length > DENSE_EDGE_COUNT;
  const selectedAssetUuid =
    selectedNode?.label === 'Asset' ? selectedNode.id : assetIdByTail.get(selectedNode?.asset_key);
  const busy = assetsLoading || loading;
  const loadError = assetsError || error;
  const showGalaxyWait = isGalaxy && busy;

  useEffect(() => {
    setSelectedNode(null);
  }, [tail, showPartsSystems, isGalaxy]);

  const selectGuided = (view) => {
    setSelectedNode(null);
    if (view.id === 'galaxy') {
      setChosenTail('');
      return;
    }
    const clean = (s) => String(s || '').toUpperCase().replace(/^N/, '');
    const target = clean(view.id);
    const match = aircraft.find((a) => clean(a.tail) === target);
    if (match) {
      setChosenTail(match.tail);
      setShowPartsSystems(true);
    }
  };

  const failedFallback = (
    <GraphFallback
      data={scoped}
      tail={isGalaxy ? '' : tail}
      reason={VIEWER_FAILED_REASON}
      searchQuery={search}
      typeFilters={typeFilters}
    />
  );

  function renderMain() {
    if (loadError) {
      return (
        <div className="p-6">
          <ErrorCard message={loadError} onRetry={handleRetry} />
        </div>
      );
    }
    if (showGalaxyWait) {
      return <GalaxyLoading />;
    }
    if (busy && !scoped.nodes?.length) {
      return <Skeleton variant="card" lines={6} className="p-6" />;
    }
    if (!scoped.nodes.length) {
      return (
        <div className="p-6">
          <EmptyState
            title="No graph data yet"
            body="No aircraft or service records are stored yet. Ingest service records and they will appear here."
          />
        </div>
      );
    }
    if (!webgl || viewMode === 'table') {
      return (
        <GraphFallback
          data={scoped}
          tail={isGalaxy ? '' : tail}
          reason={!webgl ? NO_WEBGL_REASON : TABLE_MODE_REASON}
          searchQuery={search}
          typeFilters={typeFilters}
        />
      );
    }
    return (
      <>
        {dense && (
          <p
            id="graph-density-warning"
            className="absolute left-4 top-4 z-20 max-w-sm rounded-md border border-amber-500/40 bg-amber-50/95 px-3 py-2 text-xs text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-400"
          >
            {scoped.edges.length} edges is dense. Pick one aircraft for a clearer correction trail —
            or keep exploring the galaxy.
          </p>
        )}
        <ErrorBoundary
          resetKey={`${tail}:${showPartsSystems}:${isGalaxy ? 'galaxy' : selectedAssetId || 'none'}`}
          fallback={failedFallback}
          onError={(err) => console.error('Graph render failed:', err)}
        >
          <Suspense fallback={isGalaxy ? <GalaxyLoading /> : <Skeleton variant="card" lines={6} className="p-6" />}>
            <GraphViewer
              data={scoped}
              searchQuery={search}
              typeFilters={typeFilters}
              onNodeSelect={setSelectedNode}
            />
            <GraphSidePanel
              node={selectedNode}
              assetUuid={selectedAssetUuid}
              onClose={() => setSelectedNode(null)}
            />
          </Suspense>
        </ErrorBoundary>
      </>
    );
  }

  const scopeLabel = isGalaxy
    ? 'Whole fleet (galaxy)'
    : tail
      ? `Aircraft ${tail}`
      : 'Aircraft';

  return (
    <div className="flex h-full flex-col">
      <div className="px-6 pt-4">
        <PageHeader
          title="Knowledge Graph"
          description="Stored aircraft, service records and the relationships between them"
          actions={
            <div className="flex flex-wrap items-center gap-3">
              {!busy && !loadError && (
                <span
                  id="graph-scope-chip"
                  className="rounded-full border border-orange-300 bg-orange-100/90 px-2.5 py-0.5 text-xs font-medium text-[#9A3412] dark:border-accent/20 dark:bg-accent/10 dark:text-accent"
                >
                  {scopeLabel}: {scoped.nodes.length} nodes · {scoped.edges.length} edges
                  {hitCap ? ' (loaded cap reached — graph may be incomplete)' : ''}
                </span>
              )}
              <div className="relative">
                <MagnifyingGlassIcon className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-secondary" aria-hidden="true" />
                <input
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search nodes…"
                  aria-label="Search nodes"
                  className="halite-input py-2 pl-9 pr-4 text-sm"
                />
              </div>
              {webgl && (
                <Button
                  size="sm"
                  variant={viewMode === 'table' ? 'primary' : 'outline'}
                  aria-pressed={viewMode === 'table'}
                  onClick={() => setViewMode((v) => (v === '3d' ? 'table' : '3d'))}
                >
                  {viewMode === 'table' ? (
                    <>
                      <CubeIcon className="h-4 w-4" aria-hidden="true" /> 3D graph
                    </>
                  ) : (
                    <>
                      <TableCellsIcon className="h-4 w-4" aria-hidden="true" /> Table view
                    </>
                  )}
                </Button>
              )}
              <Button variant="ghost" onClick={handleRetry} aria-label="Refresh graph" title="Refresh">
                <ArrowPathIcon className={`h-4 w-4 ${busy ? 'animate-spin' : ''}`} aria-hidden="true" />
              </Button>
            </div>
          }
        />
      </div>

      <div className="flex min-h-0 flex-1 flex-col overflow-hidden md:flex-row">
        <aside className="max-h-[40%] w-full shrink-0 overflow-y-auto border-b border-theme bg-surface/50 p-4 dark:bg-transparent md:max-h-none md:w-64 md:border-b-0 md:border-r">
          <div className="mb-4 space-y-2 border-b border-theme pb-4">
            <p className="eyebrow">Guided views</p>
            <div className="flex flex-wrap gap-1.5">
              {GUIDED_VIEWS.map((view) => (
                <button
                  key={view.id}
                  type="button"
                  onClick={() => selectGuided(view)}
                  className="rounded-md border border-theme bg-surface px-2 py-1 text-[11px] font-medium text-primary transition hover:border-accent hover:text-accent-ink dark:hover:text-accent"
                >
                  {view.label}
                </button>
              ))}
            </div>
          </div>

          <label htmlFor="graph-aircraft" className="font-sans text-xs font-semibold uppercase tracking-wider text-secondary">
            Aircraft
          </label>
          <select
            id="graph-aircraft"
            value={isGalaxy ? '' : tail}
            onChange={(e) => {
              setChosenTail(e.target.value);
              setSelectedNode(null);
            }}
            className="halite-input mt-2 w-full py-2 text-sm"
          >
            <option value="">All aircraft (galaxy)</option>
            {aircraft.map((a) => (
              <option key={a.id} value={a.tail}>
                {a.tail} · {a.records} rec{a.corrections ? ` · ${a.corrections} corr.` : ''}
              </option>
            ))}
          </select>

          <label className="mt-4 flex cursor-pointer items-center gap-2 font-sans text-xs font-medium text-primary">
            <input
              type="checkbox"
              checked={showPartsSystems}
              onChange={(e) => {
                setShowPartsSystems(e.target.checked);
                setSelectedNode(null);
              }}
              className="halite-checkbox"
            />
            Show shared parts &amp; systems
          </label>
          {isGalaxy && (
            <p className="mt-1 font-sans text-[11px] text-secondary">
              Galaxy mode loads the full fleet graph — expect a short wait with a live progress story.
            </p>
          )}

          <h2 className="mt-6 font-sans text-xs font-semibold uppercase tracking-wider text-secondary">Filter by type</h2>
          <div className="mt-3 space-y-2">
            {visibleLabels.map((type) => (
              <label key={type} className="flex cursor-pointer items-center gap-2 font-sans text-sm text-primary">
                <input
                  type="checkbox"
                  checked={!!typeFilters[type]}
                  onChange={() => setTypeFilters((prev) => ({ ...prev, [type]: !prev[type] }))}
                  className="halite-checkbox"
                />
                {type}
                <span className="ml-auto font-sans text-xs text-secondary">{nodeCounts[type] || 0}</span>
              </label>
            ))}
          </div>

          <h2 className="mt-6 font-sans text-xs font-semibold uppercase tracking-wider text-secondary">Relationships</h2>
          <ul id="graph-edge-legend" className="mt-3 space-y-3">
            {Object.keys(visibleEdgeMeaning).map((type) => (
              <li key={type} className="font-sans text-xs text-secondary">
                <span className="flex items-center gap-2 text-primary">
                  <span
                    aria-hidden="true"
                    className="inline-block h-1 w-5 rounded"
                    style={{ background: EDGE_SWATCH[type] }}
                  />
                  {type}
                  <span className="ml-auto text-secondary">{edgeCounts[type] || 0}</span>
                </span>
                <span className="mt-1 block">{visibleEdgeMeaning[type]}</span>
              </li>
            ))}
          </ul>

          <p className="mt-6 font-sans text-xs text-secondary">
            Drag to rotate · Scroll to zoom · Click a node for details
          </p>
        </aside>

        <div className="relative min-h-[320px] flex-1">
          {renderMain()}
        </div>
      </div>
    </div>
  );
}
