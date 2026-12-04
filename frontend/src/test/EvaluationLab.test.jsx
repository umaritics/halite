import React from 'react';
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import EvaluationLabPage from '../features/evaluation/EvaluationLabPage';
import { evaluationAPI } from '../features/evaluation/api';

vi.mock('../features/evaluation/api', () => ({
  evaluationAPI: {
    summary: vi.fn(),
    overview: vi.fn(),
    runs: vi.fn(),
    run: vi.fn(),
    pairs: vi.fn(),
    replay: vi.fn(),
  },
}));

const sampleOverview = {
  suite_b_test: [
    {
      method_key: 'b0',
      ranker: 'b0',
      label: 'B0 · Mid heuristic (frozen)',
      split: 'test',
      split_year: 2025,
      pairs_evaluated: 141,
      pairs_skipped: 0,
      top1_accuracy: 0.1489,
      top3_accuracy: 0.2766,
      top5_accuracy: 0.3191,
      top1_ci_95: [0.0922, 0.2057],
      source_file: 'suite_b_test_2025_all_rankers.json',
      generated_at: '2026-11-26T08:58:18+00:00',
    },
    {
      method_key: 'b5',
      ranker: 'b5',
      label: 'B5 · Hybrid RRF (B2+B3)',
      split: 'test',
      split_year: 2025,
      pairs_evaluated: 141,
      pairs_skipped: 0,
      top1_accuracy: 0.2057,
      top3_accuracy: 0.3617,
      top5_accuracy: 0.4043,
      top1_ci_95: [0.1418, 0.2766],
      embedding_model: 'BAAI/bge-small-en-v1.5',
      source_file: 'suite_b_test_2025_all_rankers.json',
      generated_at: '2026-11-26T08:58:18+00:00',
    },
  ],
  suite_b_tune: [
    {
      method_key: 'b2',
      ranker: 'b2',
      label: 'B2 · BM25 lexical',
      split: 'tune',
      split_year: 2024,
      pairs_evaluated: 345,
      pairs_skipped: 7,
      top1_accuracy: 0.2638,
      top3_accuracy: 0.3884,
      top5_accuracy: 0.4551,
      top1_ci_95: [0.2203, 0.313],
      source_file: 'suite_b_tune_2024_all.json',
      generated_at: '2026-12-01T18:34:07+00:00',
    },
  ],
  rq3: {
    test: {
      suite: 'RQ3',
      split: 'test',
      pairs_evaluated: 82,
      lambda_aware: 0.3,
      unaware: { y_top1: 0.1098, y_above_x: 0.9024, y_top1_ci_95: [0.0488, 0.1707] },
      aware: { y_top1: 0.1098, y_above_x: 0.9024, y_top1_ci_95: [0.0488, 0.1707] },
      source_file: 'rq3_test_2025.json',
    },
  },
  b6_weights: {
    source_file: 'b6_weights_2024.json',
    mean_mrr: 0.341209,
    weights: { a_bm25: 1.0, b_dense: 0.0, c_scope: 0.0, e_recency: 0.0 },
    note: 'Fit on 2024 only; evaluate once on 2025 without retuning.',
  },
  latency: {
    mode: 'mid_heuristic',
    n: 141,
    p50_ms: 182.68,
    p95_ms: 276.17,
    target_p95_ms: 500,
  },
  artifacts: [{ id: 'suite_b_test_2025_all_rankers', path: 'suite_b_test_2025_all_rankers.json' }],
  runs: [{ id: 'suite_b_test_2025_all_rankers' }],
  pairs_available: true,
};

const samplePairs = {
  available: true,
  source: 'correction_pairs.csv',
  total: 1,
  pairs: [
    {
      pair_id: 'AALA202501025620',
      superseded_record_id: 'AALA202501025620',
      superseding_record_id: 'AALA202501035620',
      tail_number: '811NN',
      superseded_part: 'SIGN',
      superseding_part: 'LIGHT',
      source_year: '2025',
    },
  ],
};

const sampleReplay = {
  pair: samplePairs.pairs[0],
  original: { record_id: 'AALA202501025620', text: 'SIGN MISSING', occurred_at: '2025-01-01' },
  correction: { record_id: 'AALA202501035620', text: 'REPLACED LIGHT ASSEMBLY', occurred_at: '2025-01-03' },
  old_part: 'SIGN',
  target_part: 'LIGHT',
  target_rank_before: 2,
  target_rank_after: 1,
  rank_delta: 1,
  comparisons: [
    {
      id: 'unaware',
      label: 'Correction-unaware (λ = 1.0)',
      top5: [
        { rank: 1, part_name: 'SIGN', score: 3.1, evidence_count: 1, is_target: false, breakdown: { bm25: 3.1, graph: 0.25, validity_penalty: 0 } },
        { rank: 2, part_name: 'LIGHT', score: 2.8, evidence_count: 2, is_target: true, breakdown: { bm25: 2.8, graph: 0.25, validity_penalty: 0 } },
      ],
    },
    {
      id: 'aware',
      label: 'Correction-aware (λ = 0.3)',
      top5: [
        { rank: 1, part_name: 'LIGHT', score: 2.9, evidence_count: 2, is_target: true, breakdown: { bm25: 2.9, graph: 0.25, validity_penalty: 0.3 } },
      ],
    },
  ],
  method_comparisons: [
    { id: 'b2', label: 'B2 · BM25 lexical', top5: [{ rank: 1, part_name: 'LIGHT', score: 2.9, is_target: true }] },
  ],
};

describe('EvaluationLabPage', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    window.matchMedia = (query) => ({ matches: false, media: query, addEventListener() {}, removeEventListener() {} });
    globalThis.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
  });

  it('shows loading skeleton initially', () => {
    evaluationAPI.overview.mockReturnValue(new Promise(() => {}));
    evaluationAPI.pairs.mockReturnValue(new Promise(() => {}));
    render(
      <MemoryRouter>
        <EvaluationLabPage />
      </MemoryRouter>,
    );
    expect(screen.getByRole('heading', { name: 'Evaluation Lab' })).toBeInTheDocument();
    expect(screen.getAllByRole('status').length).toBeGreaterThan(0);
  });

  it('shows an error card with retry and recovers cleanly', async () => {
    evaluationAPI.overview
      .mockRejectedValueOnce(new Error('network'))
      .mockResolvedValueOnce({ data: sampleOverview });
    evaluationAPI.pairs.mockResolvedValue({ data: samplePairs });
    evaluationAPI.replay.mockResolvedValue({ data: sampleReplay });

    render(
      <MemoryRouter>
        <EvaluationLabPage />
      </MemoryRouter>,
    );

    const alert = await screen.findByRole('alert');
    expect(alert).toHaveTextContent(/Could not load evaluation results/);
    fireEvent.click(within(alert).getByRole('button', { name: 'Try again' }));
    expect(await screen.findByRole('figure', { name: /Suite B resolution prediction/ })).toBeInTheDocument();
  });

  it('shows an empty state when no runs are committed', async () => {
    evaluationAPI.overview.mockResolvedValue({
      data: { suite_b_test: [], suite_b_tune: [], rq3: {}, artifacts: [], runs: [] },
    });
    evaluationAPI.pairs.mockResolvedValue({ data: { available: false, pairs: [] } });
    render(
      <MemoryRouter>
        <EvaluationLabPage />
      </MemoryRouter>,
    );
    expect(await screen.findByText('No evaluation runs committed')).toBeInTheDocument();
  });

  it('renders Suite B chart, metadata, ablation table, RQ3, and case replay from API data', async () => {
    evaluationAPI.overview.mockResolvedValue({ data: sampleOverview });
    evaluationAPI.pairs.mockResolvedValue({ data: samplePairs });
    evaluationAPI.replay.mockResolvedValue({ data: sampleReplay });

    render(
      <MemoryRouter>
        <EvaluationLabPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('2025 · n=141')).toBeInTheDocument();
    expect(screen.getAllByText('20.6%').length).toBeGreaterThan(0);
    expect(screen.getByText('276.17 ms p95')).toBeInTheDocument();
    expect(screen.getByText('BAAI/bge-small-en-v1.5')).toBeInTheDocument();
    expect(screen.getByText(/n=82 named-to-named pairs/)).toBeInTheDocument();
    expect((await screen.findAllByText('Target part')).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText('#2 → #1')).toBeInTheDocument();
    expect(screen.getByText(/Moved up ↑1/)).toBeInTheDocument();

    // Switch to 2024 Selection split
    fireEvent.click(screen.getByRole('button', { name: '2024 Selection (Tune)' }));
    await waitFor(() => expect(screen.getByText('2024 · n=345')).toBeInTheDocument());
    expect(screen.getAllByText('26.4%').length).toBeGreaterThan(0);
  });

  it('renders numbers strictly from the API response without hand-typed constants', async () => {
    const customOverview = {
      ...sampleOverview,
      suite_b_test: [
        {
          ...sampleOverview.suite_b_test[1],
          pairs_evaluated: 999,
          top1_accuracy: 0.777,
          top3_accuracy: 0.888,
          top5_accuracy: 0.999,
        },
      ],
    };
    evaluationAPI.overview.mockResolvedValue({ data: customOverview });
    evaluationAPI.pairs.mockResolvedValue({ data: { available: false, pairs: [] } });
    render(
      <MemoryRouter>
        <EvaluationLabPage />
      </MemoryRouter>,
    );
    expect(await screen.findByText('2025 · n=999')).toBeInTheDocument();
    expect(screen.getAllByText('77.7%').length).toBeGreaterThan(0);
    expect(screen.queryByText('20.6%')).toBeNull();
  });
});
