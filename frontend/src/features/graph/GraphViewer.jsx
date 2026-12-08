import { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import ForceGraph3D from 'react-force-graph-3d';
import { Link } from 'react-router-dom';
import { useTheme } from '../../context/ThemeContext';
import { formatDate } from '../../utils/format';
import { getNodeLabel } from './nodeLabel';

// Correction edges (SUPERSEDES, computed by the conflict engine) are drawn apart from the
// stored ordering/ownership edges so they can be found at a glance.
const CORRECTION_EDGE = 'SUPERSEDES';
const CORRECTION_COLOR_DARK = '#E5A100';
const CORRECTION_COLOR_LIGHT = '#B45309';

const NODE_COLORS_DARK = {
  Asset: '#FF9E5E',
  ServiceRecord: '#B34A00',
  Part: '#0284C7',
  System: '#8B5CF6',
};

const NODE_COLORS_LIGHT = {
  Asset: '#C2410C',
  ServiceRecord: '#0369A1',
  Part: '#047857',
  System: '#6D28D9',
};

function getNodeColor(node, isDark) {
  if (node.label === 'ServiceRecord' && node.status === 'superseded') {
    return isDark ? '#555555' : '#64748B';
  }
  const palette = isDark ? NODE_COLORS_DARK : NODE_COLORS_LIGHT;
  return palette[node.label] || (isDark ? '#E8650A' : '#B84700');
}

export default function GraphViewer({ data, onNodeSelect, searchQuery = '', typeFilters = {} }) {
  const fgRef = useRef();
  const containerRef = useRef();
  const { isDark } = useTheme();
  const [size, setSize] = useState({ w: 800, h: 520 });
  const [error, setError] = useState(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return undefined;

    const measure = () => {
      const w = Math.max(el.clientWidth || 0, 320);
      const h = Math.max(el.clientHeight || 0, 320);
      setSize({ w, h });
    };

    measure();
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    const t1 = setTimeout(measure, 50);
    const t2 = setTimeout(measure, 250);
    return () => {
      ro.disconnect();
      clearTimeout(t1);
      clearTimeout(t2);
      document.body.style.cursor = '';
    };
  }, []);

  const graphData = useMemo(() => {
    const activeTypes = Object.entries(typeFilters)
      .filter(([, v]) => v)
      .map(([k]) => k);

    let nodes = (data.nodes || []).map((n) => ({
      ...n,
      id: n.id,
      label: n.label || 'Node',
      name: getNodeLabel(n),
      color: getNodeColor(n, isDark),
      // The aircraft is the hub; its records stay small so dozens of them remain distinguishable.
      val: n.label === 'Asset' ? 14 : n.label === 'ServiceRecord' ? 3 : 5,
      displayName: getNodeLabel(n),
    }));

    nodes = nodes.filter((n) => activeTypes.includes(n.label));
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      nodes = nodes.filter((n) => n.displayName.toLowerCase().includes(q));
    }

    const ids = new Set(nodes.map((n) => n.id));
    const links = (data.edges || [])
      .map((e) => ({
        source: typeof e.source === 'object' ? e.source.id : e.source,
        target: typeof e.target === 'object' ? e.target.id : e.target,
        type: e.type,
      }))
      .filter((e) => ids.has(e.source) && ids.has(e.target));

    return { nodes, links };
  }, [data, searchQuery, typeFilters, isDark]);

  useEffect(() => {
    if (!fgRef.current || !graphData.nodes.length) return undefined;
    // Space the layout out so a small graph's edges are not hidden behind its nodes.
    const link = fgRef.current.d3Force?.('link');
    link?.distance?.(70);
    fgRef.current.d3Force?.('charge')?.strength?.(-140);
    const t = setTimeout(() => {
      try {
        fgRef.current.zoomToFit(500, 80);
      } catch (err) {
        setError(String(err));
      }
    }, 400);
    return () => clearTimeout(t);
  }, [graphData]);

  const handleClick = useCallback(
    (node) => {
      if (node) onNodeSelect?.(node);
    },
    [onNodeSelect],
  );

  const bg = isDark ? '#000000' : '#E6EEF8';
  const linkCol = isDark ? 'rgba(232,101,10,0.55)' : 'rgba(30,64,175,0.42)';
  const correctionColor = isDark ? CORRECTION_COLOR_DARK : CORRECTION_COLOR_LIGHT;
  // Animated particles on every edge are heavy on a dense graph; keep them for corrections
  // always, and for other edges only while the view is small enough to stay smooth.
  const particlesOnAll = graphData.links.length <= 600;

  return (
    <div
      ref={containerRef}
      className="relative h-full min-h-[320px] w-full overflow-hidden"
    >
      {error && (
        <div className="absolute left-4 top-4 z-20 rounded-md bg-red-500/10 px-3 py-2 text-xs text-red-700 dark:text-red-400">
          Graph render error: {error}
        </div>
      )}

      {graphData.nodes.length === 0 ? (
        <div className="flex h-full min-h-[320px] items-center justify-center">
          <p className="font-sans text-sm text-secondary">No nodes match current filters</p>
        </div>
      ) : (
        <ForceGraph3D
          ref={fgRef}
          graphData={graphData}
          width={size.w}
          height={size.h}
          backgroundColor={bg}
          showNavInfo={false}
          nodeLabel="displayName"
          nodeColor={(n) => n.color}
          nodeVal={(n) => n.val || 5}
          nodeRelSize={4}
          nodeOpacity={1}
          linkColor={(l) => (l.type === CORRECTION_EDGE ? correctionColor : linkCol)}
          linkWidth={(l) => (l.type === CORRECTION_EDGE ? 3.5 : 1.5)}
          linkOpacity={0.8}
          linkDirectionalParticles={(l) => (l.type === CORRECTION_EDGE ? 4 : particlesOnAll ? 2 : 0)}
          linkDirectionalParticleWidth={2}
          linkDirectionalParticleColor={(l) => (l.type === CORRECTION_EDGE ? correctionColor : '#E8650A')}
          onNodeClick={handleClick}
          onNodeHover={(node) => {
            document.body.style.cursor = node ? 'pointer' : 'default';
          }}
          // Settle the layout before the first frame so the camera fits to the final positions even
          // when frames are slow; very large views keep a short animated settle instead.
          warmupTicks={graphData.nodes.length > 600 ? 30 : 120}
          cooldownTicks={graphData.nodes.length > 600 ? 80 : 0}
          cooldownTime={3000}
          onEngineStop={() => {
            try {
              fgRef.current?.zoomToFit(400, 60);
            } catch {
              /* ignore */
            }
          }}
        />
      )}

      <div className="pointer-events-none absolute bottom-3 left-3 rounded-md border border-theme bg-white/90 px-2.5 py-1 font-sans text-[11px] text-secondary shadow-sm dark:border-transparent dark:bg-black/60">
        {graphData.nodes.length} nodes · {graphData.links.length} links · drag to rotate
      </div>
    </div>
  );
}

// `assetUuid` (optional) is the aircraft's id, used to link into the asset history page.
export function GraphSidePanel({ node, onClose, assetUuid }) {
  useEffect(() => {
    if (!node) return undefined;
    const onKeyDown = (event) => {
      if (event.key === 'Escape') onClose?.();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [node, onClose]);

  if (!node) return null;

  const isRecord = node.label === 'ServiceRecord';
  const isAsset = node.label === 'Asset';
  const isPart = node.label === 'Part';
  const isSystem = node.label === 'System';

  return (
    <div
      role="region"
      aria-label="Selected graph node details"
      className="halite-card absolute right-4 top-4 z-10 max-h-[calc(100%-2rem)] w-80 overflow-y-auto p-4 shadow-xl"
    >
      <div className="flex items-start justify-between">
        <div>
          <span className="font-sans text-xs font-semibold uppercase text-accent-ink dark:text-accent">
            {node.label}
          </span>
          <h3 className="font-brand mt-1 text-primary">{node.displayName || getNodeLabel(node)}</h3>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close details"
          className="rounded p-1 text-secondary hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent"
        >
          <span aria-hidden="true">✕</span>
        </button>
      </div>

      <div className="mt-4 space-y-2 font-sans text-sm text-secondary">
        {node.status && (
          <p>
            <span className="font-medium text-primary">Status:</span> {node.status}
          </p>
        )}
        {isRecord && (
          <div id="graph-record-details" className="space-y-1">
            <p><span className="font-medium text-primary">Record:</span> <span className="font-mono text-xs text-primary">{node.record_id}</span></p>
            {node.asset_key && <p><span className="font-medium text-primary">Aircraft:</span> {node.asset_key}</p>}
            <p><span className="font-medium text-primary">Date:</span> {formatDate(node.occurred_at)}</p>
            {node.part_name && <p><span className="font-medium text-primary">Part:</span> {node.part_name}</p>}
            {node.jasc_code && <p><span className="font-medium text-primary">JASC:</span> {node.jasc_code}</p>}
            {node.source && <p><span className="font-medium text-primary">Source:</span> {node.source}</p>}
            {node.text && <p className="whitespace-pre-wrap text-xs text-primary">{String(node.text).slice(0, 280)}{String(node.text).length > 280 ? '…' : ''}</p>}
          </div>
        )}
        {isAsset && (
          <div id="graph-asset-details" className="space-y-1">
            {node.tail_number && <p><span className="font-medium text-primary">Tail number:</span> {node.tail_number}</p>}
            {(node.make || node.model) && <p><span className="font-medium text-primary">Aircraft:</span> {[node.make, node.model].filter(Boolean).join(' ')}</p>}
            {node.serial_number && <p><span className="font-medium text-primary">Serial:</span> {node.serial_number}</p>}
          </div>
        )}
        {isPart && (
          <div id="graph-part-details" className="space-y-1">
            {node.name && <p><span className="font-medium text-primary">Part:</span> {node.name}</p>}
          </div>
        )}
        {isSystem && (
          <div id="graph-system-details" className="space-y-1">
            {node.jasc_code && <p><span className="font-medium text-primary">JASC:</span> {node.jasc_code}</p>}
            {node.ata_chapter && <p><span className="font-medium text-primary">ATA chapter:</span> {node.ata_chapter}</p>}
          </div>
        )}
        {node.reasoning && <p className="whitespace-pre-wrap">{node.reasoning}</p>}
        {node.description && <p>{node.description}</p>}
        {node.file_path && (
          <p>
            <span className="font-medium text-primary">Path:</span>{' '}
            <code className="font-mono text-xs text-accent-ink dark:text-accent">{node.file_path}</code>
          </p>
        )}
      </div>

      {(isRecord || isAsset) && (assetUuid || isAsset) && (
        <Link
          to={
            isRecord
              ? `/app/asset-history/${encodeURIComponent(assetUuid)}#${encodeURIComponent(node.record_id)}`
              : `/app/asset-history/${encodeURIComponent(assetUuid || node.id)}`
          }
          className="mt-4 inline-block text-xs font-medium text-accent-ink dark:text-accent hover:underline"
        >
          Open in asset history →
        </Link>
      )}
    </div>
  );
}
