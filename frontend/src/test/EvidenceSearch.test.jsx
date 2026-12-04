import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import EvidenceSearchPage from '../features/retrieval/EvidenceSearchPage';
import { retrievalAPI } from '../features/retrieval/api';

vi.mock('../features/retrieval/api', () => ({
  retrievalAPI: {
    summary: vi.fn(),
    assets: vi.fn(),
    search: vi.fn(),
    rank: vi.fn(),
  },
}));

const sampleAssets = [
  { id: 'uuid-1', tail_number: 'N813SK', record_count: 15 },
  { id: 'uuid-2', tail_number: 'N991AN', record_count: 8 },
];

const sampleResult = {
  mode: 'hybrid_rrf',
  ranker_version: 'hybrid_rrf-v1',
  took_ms: 42.5,
  warnings: [],
  hypotheses: [
    {
      part_name: 'EMERGENCY LIGHT',
      score: 0.4215,
      rank: 1,
      evidence_count: 2,
      sources: ['asset_history', 'fleet_match'],
      breakdown: { bm25: 0.25, dense: 0.1, graph: 0.0715, validity_penalty: 0 },
    },
  ],
  hits: [
    {
      record_id: 'AALA202501025620',
      asset_key: 'N813SK',
      asset_uuid: 'uuid-1',
      occurred_at: '2025-01-01',
      part_name: 'SIGN',
      jasc_code: '3350',
      text: 'EMERGENCY EXIT SIGN MISSING ABOVE 14A.',
      is_superseded: true,
      superseded_by: 'AALA202501035620',
      scope: 'same_aircraft',
      scores: {
        combined: 0.24,
        part_overlap: 0.5,
        text_overlap: 0.4,
        fleet_match: 0.0,
        validity_factor: 0.3,
      },
    },
    {
      record_id: 'AALA202501035620',
      asset_key: 'N991AN',
      asset_uuid: 'uuid-2',
      occurred_at: '2025-01-03',
      part_name: 'EMERGENCY LIGHT',
      jasc_code: '3350',
      text: 'REPLACED EMERGENCY AISLE LIGHT ASSEMBLY.',
      is_superseded: false,
      superseded_by: null,
      scope: 'same_model',
      scores: {
        combined: 0.81,
        part_overlap: 0.75,
        text_overlap: 0.65,
        fleet_match: 0.81,
        validity_factor: 1.0,
      },
    },
  ],
};

describe('EvidenceSearchPage', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    retrievalAPI.assets.mockResolvedValue({ data: sampleAssets });
  });

  it('shows the initial empty prompt before searching', async () => {
    render(
      <MemoryRouter>
        <EvidenceSearchPage />
      </MemoryRouter>,
    );
    expect(await screen.findByText('Search historical service evidence')).toBeInTheDocument();
  });

  it('submits search, renders hypotheses, signal scores, superseded link, and asset history link', async () => {
    retrievalAPI.search.mockResolvedValue({ data: sampleResult });
    render(
      <MemoryRouter>
        <EvidenceSearchPage />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByLabelText(/Symptom or fault description/i), {
      target: { value: 'emergency light inoperative' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Search evidence' }));

    expect(await screen.findByText('AALA202501025620')).toBeInTheDocument();
    expect(screen.getByText('AALA202501035620', { selector: 'span' })).toBeInTheDocument();
    expect(screen.getByText('Superseded')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'AALA202501035620' })).toHaveAttribute(
      'href',
      '/app/asset-history/uuid-1#AALA202501035620',
    );
    expect(screen.getByText(/1\. EMERGENCY LIGHT/)).toBeInTheDocument();
    expect(screen.getByText(/BM25: 0\.250/)).toBeInTheDocument();
    expect(screen.getAllByText('Combined').length).toBe(2);
    const results = screen.getByRole('region', { name: 'Evidence results' });
    expect(within(results).getByText('This aircraft')).toBeInTheDocument();
    expect(within(results).getByText('Same type')).toBeInTheDocument();
  });

  it('re-runs the query when toggling between keyword, semantic, and hybrid modes', async () => {
    retrievalAPI.search.mockResolvedValue({ data: sampleResult });
    render(
      <MemoryRouter>
        <EvidenceSearchPage />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByLabelText(/Symptom or fault description/i), {
      target: { value: 'pump leak' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Search evidence' }));
    await screen.findByText('AALA202501025620');

    fireEvent.click(screen.getByRole('button', { name: /Keyword · BM25/ }));
    await waitFor(() => expect(retrievalAPI.search).toHaveBeenCalledTimes(2));
    expect(retrievalAPI.search.mock.calls[1][0]).toMatchObject({
      query: 'pump leak',
      mode: 'bm25',
    });

    fireEvent.click(screen.getByRole('button', { name: /Semantic · Dense/ }));
    await waitFor(() => expect(retrievalAPI.search).toHaveBeenCalledTimes(3));
    expect(retrievalAPI.search.mock.calls[2][0]).toMatchObject({ mode: 'dense' });
  });

  it('shows warnings when the backend falls back and recovers from search errors', async () => {
    retrievalAPI.search
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValueOnce({
        data: {
          ...sampleResult,
          mode: 'mid_heuristic',
          warnings: ['Requested ranker dense is unavailable (no SDR corpus); using mid_heuristic.'],
        },
      });
    render(
      <MemoryRouter>
        <EvidenceSearchPage />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByLabelText(/Symptom or fault description/i), {
      target: { value: 'pump leak' },
    });
    fireEvent.click(screen.getByRole('button', { name: 'Search evidence' }));

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent(/Search failed/);
    fireEvent.click(screen.getByRole('button', { name: 'Try again' }));

    expect(await screen.findByText(/Requested ranker dense is unavailable/)).toBeInTheDocument();
  });
});
