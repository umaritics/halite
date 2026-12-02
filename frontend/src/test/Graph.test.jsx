import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import Graph, { MAINT_GRAPH_LIMIT } from '../features/graph/Graph';
import { GraphSidePanel } from '../features/graph/GraphViewer';
import { ThemeProvider } from '../context/ThemeContext';
import * as client from '../api/client';

// WebGL is unavailable in jsdom: record the props the page hands to the renderer instead.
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
vi.mock('../api/client', () => ({ graphAPI: { overview: vi.fn() } }));

globalThis.ResizeObserver = globalThis.ResizeObserver || class { observe() {} unobserve() {} disconnect() {} };

const overview = client.graphAPI.overview;
const nodes = [
  { id: 'a1', label: 'Asset', tail_number: '813SK' },
  { id: 'a2', label: 'Asset', tail_number: '105NN' },
  { id: 'r1', label: 'ServiceRecord', record_id: 'R1', asset_key: '813SK', occurred_at: '2025-01-01', part_name: 'PUMP' },
  { id: 'r2', label: 'ServiceRecord', record_id: 'R2', asset_key: '813SK', occurred_at: '2025-02-01', part_name: 'SWITCH' },
  { id: 'r3', label: 'ServiceRecord', record_id: 'R3', asset_key: '105NN', occurred_at: '2025-03-01' },
  { id: 'd1', label: 'Decision', title: 'legacy software node' },
];
const edges = [
  { source: 'r1', target: 'a1', type: 'ABOUT' },
  { source: 'r2', target: 'a1', type: 'ABOUT' },
  { source: 'r2', target: 'r1', type: 'PRECEDED_BY' },
  { source: 'r2', target: 'r1', type: 'SUPERSEDES' },
  { source: 'r3', target: 'a2', type: 'ABOUT' },
];
const renderPage = () => render(<ThemeProvider><MemoryRouter><Graph /></MemoryRouter></ThemeProvider>);

describe('Graph page', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    fg.last = null;
    fg.crash = false;
    // jsdom has no WebGL: pretend it exists unless a test removes it.
    window.WebGLRenderingContext = function WebGLRenderingContext() {};
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({});
    overview.mockResolvedValue({ data: { nodes, edges } });
  });

  it('lists the aircraft as text, with corrections marked, when the browser has no WebGL', async () => {
    delete window.WebGLRenderingContext;
    renderPage();
    expect(await screen.findByText(/needs WebGL/)).toBeInTheDocument();
    expect(screen.queryByTestId('force-graph')).toBeNull();
    expect(screen.getByText(/Aircraft 813SK: 3 nodes · 4 edges · 1 correction$/)).toBeInTheDocument();
    const nodesTable = screen.getByRole('table', { name: 'Nodes' });
    expect(within(nodesTable).getByText('R1')).toBeInTheDocument();
    expect(within(nodesTable).getByText('Superseded')).toBeInTheDocument();
    expect(within(within(nodesTable).getByRole('row', { name: /R2/ })).getByText('Correction')).toBeInTheDocument();
    const edgesTable = screen.getByRole('table', { name: 'Edges' });
    expect(within(edgesTable).getByText('SUPERSEDES')).toBeInTheDocument();
    expect(within(within(edgesTable).getByRole('row', { name: /SUPERSEDES/ })).getByText('Correction')).toBeInTheDocument();
    // the rest of the page still works
    expect(screen.getByLabelText('Aircraft')).toHaveValue('813SK');
  });

  it('shows the same text view, not a crash, when the 3D viewer throws', async () => {
    fg.crash = true;
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {});
    renderPage();
    expect(await screen.findByText(/could not be drawn/)).toBeInTheDocument();
    expect(screen.getByRole('table', { name: 'Nodes' })).toBeInTheDocument();
    expect(screen.getByRole('table', { name: 'Edges' })).toBeInTheDocument();
    expect(screen.getByLabelText('Aircraft')).toBeInTheDocument();
    spy.mockRestore();
  });

  it('asks the backend for enough nodes rather than its 200-node default', async () => {
    renderPage();
    await screen.findByTestId('force-graph');
    expect(overview).toHaveBeenCalledWith(MAINT_GRAPH_LIMIT);
    expect(MAINT_GRAPH_LIMIT).toBeGreaterThan(2227);
  });

  it('opens on the aircraft with the most records and shows only its real subgraph', async () => {
    renderPage();
    await screen.findByTestId('force-graph');
    expect(screen.getByLabelText('Aircraft')).toHaveValue('813SK');
    expect(fg.last.graphData.nodes.map((n) => n.id).sort()).toEqual(['a1', 'r1', 'r2']);
    expect(fg.last.graphData.links).toHaveLength(4);
  });

  it('states the true node and edge counts and no longer claims a 2000-node cap', async () => {
    renderPage();
    expect(await screen.findByText(/Aircraft 813SK: 3 nodes · 4 edges/)).toBeInTheDocument();
    expect(screen.queryByText(/Capped at 2000/)).toBeNull();
  });

  it('warns when the loaded cap is reached because the graph may be incomplete', async () => {
    overview.mockResolvedValue({
      data: {
        nodes: Array.from({ length: MAINT_GRAPH_LIMIT }, (_, i) => ({ id: `n${i}`, label: 'Asset', tail_number: `T${i}` })),
        edges: [],
      },
    });
    renderPage();
    expect(await screen.findByText(/cap reached — graph may be incomplete/)).toBeInTheDocument();
  });

  it('never shows legacy software nodes', async () => {
    renderPage();
    await screen.findByTestId('force-graph');
    fireEvent.change(screen.getByLabelText('Aircraft'), { target: { value: '' } });
    await waitFor(() => expect(fg.last.graphData.nodes).toHaveLength(5));
    expect(fg.last.graphData.nodes.map((n) => n.id)).not.toContain('d1');
  });

  it('marks aircraft that have a stored correction in the selector', async () => {
    renderPage();
    expect(await screen.findByRole('option', { name: '813SK · 2 rec · 1 corr.' })).toBeInTheDocument();
    expect(screen.getByRole('option', { name: '105NN · 1 rec' })).toBeInTheDocument();
  });

  it('switches aircraft and shows that aircraft only', async () => {
    renderPage();
    await screen.findByTestId('force-graph');
    fireEvent.change(screen.getByLabelText('Aircraft'), { target: { value: '105NN' } });
    await waitFor(() => expect(fg.last.graphData.nodes.map((n) => n.id).sort()).toEqual(['a2', 'r3']));
  });

  it('explains each stored relationship and counts the ones in view', async () => {
    renderPage();
    await screen.findByTestId('force-graph');
    const legend = document.getElementById('graph-edge-legend');
    expect(legend.textContent).toMatch(/computed by the conflict engine/);
    expect(legend.textContent).toMatch(/from ingest ordering/);
    expect(legend.textContent).toMatch(/SUPERSEDES1/);
    expect(legend.textContent).toMatch(/ABOUT2/);
  });

  it('draws SUPERSEDES corrections apart from other edges', async () => {
    renderPage();
    await screen.findByTestId('force-graph');
    const sup = { type: 'SUPERSEDES' };
    const about = { type: 'ABOUT' };
    expect(fg.last.linkColor(sup)).not.toBe(fg.last.linkColor(about));
    expect(fg.last.linkWidth(sup)).toBeGreaterThan(fg.last.linkWidth(about));
  });

  it('settles a small layout before the first frame so the camera fits the final positions', async () => {
    renderPage();
    await screen.findByTestId('force-graph');
    expect(fg.last.warmupTicks).toBeGreaterThanOrEqual(100);
    expect(fg.last.cooldownTicks).toBe(0);
  });

  it('keeps large views to a short animated settle instead of blocking on a long warm-up', async () => {
    overview.mockResolvedValue({
      data: {
        nodes: Array.from({ length: 700 }, (_, i) => ({ id: `n${i}`, label: 'Asset', tail_number: `T${i}` })),
        edges: [],
      },
    });
    renderPage();
    await screen.findByTestId('force-graph');
    fireEvent.change(screen.getByLabelText('Aircraft'), { target: { value: '' } });
    await waitFor(() => expect(fg.last.graphData.nodes).toHaveLength(700));
    expect(fg.last.warmupTicks).toBeLessThanOrEqual(30);
    expect(fg.last.cooldownTicks).toBeGreaterThan(0);
  });

  it('labels nodes by tail number and record id, not by UUID', async () => {
    renderPage();
    await screen.findByTestId('force-graph');
    const names = fg.last.graphData.nodes.map((n) => n.displayName).sort();
    expect(names).toEqual(['813SK', 'R1', 'R2']);
  });

  it('reports a load failure with retry and no stale "port 8000" advice', async () => {
    overview.mockRejectedValueOnce(new Error('offline')).mockResolvedValueOnce({ data: { nodes, edges } });
    renderPage();
    const alert = await screen.findByRole('alert');
    expect(alert.textContent).not.toMatch(/port 8000/);
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));
    expect(await screen.findByTestId('force-graph')).toBeInTheDocument();
  });

  it('warns that the whole fleet is too dense to read', async () => {
    const big = Array.from({ length: 1600 }, (_, i) => ({ source: 'r1', target: 'a1', type: 'ABOUT', i }));
    overview.mockResolvedValue({ data: { nodes, edges: big } });
    renderPage();
    await screen.findByTestId('force-graph');
    expect(document.getElementById('graph-density-warning')).toBeNull();
    fireEvent.change(screen.getByLabelText('Aircraft'), { target: { value: '' } });
    expect(await screen.findByText(/too dense to read/)).toBeInTheDocument();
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
      .mockResolvedValueOnce({ data: { nodes, edges } })
      .mockResolvedValueOnce({ data: { nodes: extendedNodes, edges: extendedEdges } });
    renderPage();
    await screen.findByTestId('force-graph');
    fireEvent.click(screen.getByLabelText(/Show shared parts & systems/i));
    await waitFor(() => expect(overview).toHaveBeenCalledWith(MAINT_GRAPH_LIMIT, 'parts,systems'));
    await waitFor(() =>
      expect(fg.last.graphData.nodes.map((n) => n.displayName)).toEqual(
        expect.arrayContaining(['PUMP', 'JASC 2900']),
      ),
    );
  });
});

describe('GraphSidePanel', () => {
  const rec = nodes[2];
  const renderPanel = (node, props = {}) =>
    render(<ThemeProvider><MemoryRouter><GraphSidePanel node={{ ...node, displayName: node.record_id || node.tail_number }} onClose={() => {}} {...props} /></MemoryRouter></ThemeProvider>);

  it('shows a record’s stored fields and links to its asset history entry', () => {
    renderPanel(rec, { assetUuid: 'a1' });
    expect(screen.getByText('PUMP')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Open in asset history/ })).toHaveAttribute('href', '/app/asset-history/a1#R1');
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
    expect(screen.queryByText('1.00')).toBeNull();
  });

  it('shows no link for a record whose aircraft cannot be resolved', () => {
    renderPanel(rec);
    expect(screen.queryByRole('link', { name: /Open in asset history/ })).toBeNull();
  });

  it('links an aircraft node to its own history', () => {
    renderPanel(nodes[0]);
    expect(screen.getByRole('link', { name: /Open in asset history/ })).toHaveAttribute('href', '/app/asset-history/a1');
  });
});
