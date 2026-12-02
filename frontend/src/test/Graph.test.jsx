import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import Graph, { ASSET_GRAPH_LIMIT, MAINT_GRAPH_LIMIT } from '../features/graph/Graph';
import { GraphSidePanel } from '../features/graph/GraphViewer';
import { ThemeProvider } from '../context/ThemeContext';
import * as client from '../api/client';

const fg = vi.hoisted(() => ({ last: null, crash: false }));
vi.mock('react-force-graph-3d', async () => {
  const React = await import('react');
  return {
    default: React.forwardRef((props, ref) => {
      if (fg.crash) throw new Error('WebGL context lost');
      fg.last = props;
      React.useImperativeHandle(ref, () => ({ zoomToFit: () => {} }));
      return <div data-testid="force-graph" />;
    }),
  };
});
vi.mock('../api/client', () => ({
  graphAPI: { overview: vi.fn() },
  maintenanceAPI: { assets: vi.fn() },
}));

globalThis.ResizeObserver = globalThis.ResizeObserver || class { observe() {} unobserve() {} disconnect() {} };

const overview = client.graphAPI.overview;
const assetsApi = client.maintenanceAPI.assets;
const nodes = [
  { id: 'a1', label: 'Asset', tail_number: '813SK', record_count: 2 },
  { id: 'r1', label: 'ServiceRecord', record_id: 'R1', asset_key: '813SK', occurred_at: '2025-01-01', part_name: 'PUMP' },
  { id: 'r2', label: 'ServiceRecord', record_id: 'R2', asset_key: '813SK', occurred_at: '2025-02-01', part_name: 'SWITCH' },
];
const edges = [
  { source: 'r1', target: 'a1', type: 'ABOUT' },
  { source: 'r2', target: 'a1', type: 'ABOUT' },
  { source: 'r2', target: 'r1', type: 'PRECEDED_BY' },
  { source: 'r2', target: 'r1', type: 'SUPERSEDES' },
];
const assetsPage = {
  items: [
    { id: 'a1', tail_number: '813SK', record_count: 2 },
    { id: 'a2', tail_number: '105NN', record_count: 1 },
  ],
  total: 2,
  limit: 200,
  offset: 0,
};
const renderPage = () => render(<ThemeProvider><MemoryRouter><Graph /></MemoryRouter></ThemeProvider>);

describe('Graph page', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    fg.last = null;
    fg.crash = false;
    window.WebGLRenderingContext = function WebGLRenderingContext() {};
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({});
    assetsApi.mockResolvedValue({ data: assetsPage });
    overview.mockResolvedValue({
      data: { nodes, edges, meta: { view: 'asset', truncated: false } },
    });
  });

  it('lists the aircraft as text, with corrections marked, when the browser has no WebGL', async () => {
    delete window.WebGLRenderingContext;
    renderPage();
    expect(await screen.findByText(/needs WebGL/)).toBeInTheDocument();
    expect(screen.queryByTestId('force-graph')).toBeNull();
    expect(screen.getAllByText(/Aircraft 813SK: 3 nodes · 4 edges/).length).toBeGreaterThan(0);
    const nodesTable = screen.getByRole('table', { name: 'Nodes' });
    expect(within(nodesTable).getByText('R1')).toBeInTheDocument();
    expect(within(nodesTable).getByText('Superseded')).toBeInTheDocument();
    expect(screen.getByLabelText('Aircraft')).toHaveValue('813SK');
  });

  it('shows the same text view, not a crash, when the 3D viewer throws', async () => {
    fg.crash = true;
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {});
    renderPage();
    expect(await screen.findByText(/could not be drawn/)).toBeInTheDocument();
    expect(screen.getByRole('table', { name: 'Nodes' })).toBeInTheDocument();
    spy.mockRestore();
  });

  it('loads the busiest aircraft subgraph with a bounded asset limit', async () => {
    renderPage();
    await screen.findByTestId('force-graph');
    expect(assetsApi).toHaveBeenCalled();
    await waitFor(() =>
      expect(overview).toHaveBeenCalledWith(
        expect.objectContaining({ assetId: 'a1', limit: ASSET_GRAPH_LIMIT }),
      ),
    );
    expect(MAINT_GRAPH_LIMIT).toBe(ASSET_GRAPH_LIMIT);
    expect(ASSET_GRAPH_LIMIT).toBeGreaterThanOrEqual(150);
  });

  it('falls back to a large fleet slice when staging ignores asset_id', async () => {
    overview
      .mockResolvedValueOnce({
        data: {
          nodes: [{ id: 'a1', label: 'Asset', tail_number: '813SK' }],
          edges: [],
          // no meta.view=asset → old backend behavior
        },
      })
      .mockResolvedValueOnce({
        data: { nodes, edges },
      });
    renderPage();
    await screen.findByTestId('force-graph');
    await waitFor(() => expect(overview).toHaveBeenCalledTimes(2));
    expect(overview.mock.calls[1][0]).toEqual(
      expect.objectContaining({ limit: 3000 }),
    );
    expect(fg.last.graphData.nodes.map((n) => n.id).sort()).toEqual(['a1', 'r1', 'r2']);
  });

  it('opens on the aircraft with the most records and shows only its real subgraph', async () => {
    renderPage();
    await screen.findByTestId('force-graph');
    expect(screen.getByLabelText('Aircraft')).toHaveValue('813SK');
    expect(fg.last.graphData.nodes.map((n) => n.id).sort()).toEqual(['a1', 'r1', 'r2']);
    expect(fg.last.graphData.links).toHaveLength(4);
  });

  it('states the true node and edge counts', async () => {
    renderPage();
    expect(await screen.findByText(/Aircraft 813SK: 3 nodes · 4 edges/)).toBeInTheDocument();
  });

  it('warns when the loaded cap is reached because the graph may be incomplete', async () => {
    overview.mockResolvedValue({
      data: {
        nodes,
        edges,
        meta: { view: 'asset', truncated: true },
      },
    });
    renderPage();
    expect(await screen.findByText(/cap reached — graph may be incomplete/)).toBeInTheDocument();
  });

  it('marks aircraft that have a stored correction in the selector', async () => {
    renderPage();
    expect(await screen.findByRole('option', { name: '813SK · 2 rec' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: '105NN · 1 rec' })).toBeInTheDocument();
  });

  it('switches aircraft and requests that aircraft subgraph', async () => {
    overview
      .mockResolvedValueOnce({ data: { nodes, edges, meta: { view: 'asset' } } })
      .mockResolvedValueOnce({
        data: {
          nodes: [
            { id: 'a2', label: 'Asset', tail_number: '105NN', record_count: 1 },
            { id: 'r3', label: 'ServiceRecord', record_id: 'R3', asset_key: '105NN', occurred_at: '2025-03-01' },
          ],
          edges: [{ source: 'r3', target: 'a2', type: 'ABOUT' }],
          meta: { view: 'asset' },
        },
      });
    renderPage();
    await screen.findByTestId('force-graph');
    fireEvent.change(screen.getByLabelText('Aircraft'), { target: { value: '105NN' } });
    await waitFor(() =>
      expect(overview).toHaveBeenCalledWith(expect.objectContaining({ assetId: 'a2' })),
    );
    await waitFor(() => expect(fg.last.graphData.nodes.map((n) => n.id).sort()).toEqual(['a2', 'r3']));
  });

  it('explains each stored relationship and counts the ones in view', async () => {
    renderPage();
    await screen.findByTestId('force-graph');
    const legend = document.getElementById('graph-edge-legend');
    expect(legend.textContent).toMatch(/computed by the conflict engine/);
    expect(legend.textContent).toMatch(/SUPERSEDES1/);
  });

  it('labels nodes by tail number and record id, not by UUID', async () => {
    renderPage();
    await screen.findByTestId('force-graph');
    const names = fg.last.graphData.nodes.map((n) => n.displayName).sort();
    expect(names).toEqual(['813SK', 'R1', 'R2']);
  });

  it('reports a load failure with retry and no stale "port 8000" advice', async () => {
    overview.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce({
      data: { nodes, edges, meta: { view: 'asset' } },
    });
    renderPage();
    const alert = await screen.findByRole('alert');
    expect(alert.textContent).not.toMatch(/port 8000/);
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByTestId('force-graph')).toBeInTheDocument();
  });

  it('defaults to one aircraft and shows a galaxy wait state for All aircraft', async () => {
    overview
      .mockResolvedValueOnce({ data: { nodes, edges, meta: { view: 'asset' } } })
      .mockImplementationOnce(() => new Promise(() => {}));
    renderPage();
    await screen.findByTestId('force-graph');
    expect(screen.getByLabelText('Aircraft')).toHaveValue('813SK');
    expect(screen.getByRole('option', { name: 'All aircraft (galaxy)' })).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText('Aircraft'), { target: { value: '' } });
    const status = await screen.findByRole('status');
    expect(status).toHaveAttribute('aria-busy', 'true');
    expect(status.textContent).toMatch(/Retrieving|fleet|galaxy|Almost|constellation/i);
  });

  it('requests parts and systems when the shared parts & systems toggle is enabled', async () => {
    const extendedNodes = [
      ...nodes,
      { id: 'part:PUMP', label: 'Part', name: 'PUMP' },
      { id: 'system:2900', label: 'System', jasc_code: '2900', ata_chapter: '29' },
    ];
    const extendedEdges = [
      ...edges,
      { source: 'r1', target: 'part:PUMP', type: 'INVOLVES' },
      { source: 'r1', target: 'system:2900', type: 'CONCERNS' },
    ];
    overview
      .mockResolvedValueOnce({ data: { nodes, edges, meta: { view: 'asset' } } })
      .mockResolvedValueOnce({ data: { nodes: extendedNodes, edges: extendedEdges, meta: { view: 'asset' } } });
    renderPage();
    await screen.findByTestId('force-graph');
    fireEvent.click(screen.getByLabelText(/Show shared parts & systems/i));
    await waitFor(() =>
      expect(overview).toHaveBeenCalledWith(
        expect.objectContaining({ assetId: 'a1', include: 'parts,systems' }),
      ),
    );
    await waitFor(() =>
      expect(fg.last.graphData.nodes.map((n) => n.displayName)).toEqual(
        expect.arrayContaining(['PUMP', 'JASC 2900']),
      ),
    );
  });
});

describe('GraphSidePanel', () => {
  const rec = nodes[1];
  const renderPanel = (node, props = {}) =>
    render(
      <ThemeProvider>
        <MemoryRouter>
          <GraphSidePanel
            node={{ ...node, displayName: node.record_id || node.tail_number }}
            onClose={() => {}}
            {...props}
          />
        </MemoryRouter>
      </ThemeProvider>,
    );

  it('shows a record’s stored fields and links to its asset history entry', () => {
    renderPanel(rec, { assetUuid: 'a1' });
    expect(screen.getByText('PUMP')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Open in asset history/ })).toHaveAttribute(
      'href',
      '/app/asset-history/a1#R1',
    );
  });

  it('gives the close button an accessible name', () => {
    const onClose = vi.fn();
    renderPanel(rec, { onClose });
    fireEvent.click(screen.getByRole('button', { name: 'Close details' }));
    expect(onClose).toHaveBeenCalled();
  });

  it('does not show the stored confidence, which can be a legacy 1.00 placeholder', () => {
    renderPanel({ ...rec, confidence: 1, status: 'superseded' }, { assetUuid: 'a1' });
    expect(screen.queryByText(/Confidence/)).toBeNull();
  });
});
