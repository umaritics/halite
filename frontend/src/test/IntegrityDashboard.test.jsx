import React from 'react';
import { MemoryRouter } from 'react-router-dom';
import { render, screen, waitFor, fireEvent, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import IntegrityDashboard from '../features/integrity/IntegrityDashboard';
import { integrityAPI } from '../features/integrity/api';

vi.mock('../features/integrity/api', () => ({ integrityAPI: { summary: vi.fn(), calibration: vi.fn() } }));

const interval = (value, low, high) => ({ value, low, high });
const bins = (offset) => [
  { bin_low: 0, bin_high: 0.1, n: 0, mean_p: null, observed_rate: null },
  { bin_low: 0.1, bin_high: 0.2, n: 11, mean_p: 0.15 + offset, observed_rate: 0.18 },
  { bin_low: 0.8, bin_high: 0.9, n: 9, mean_p: 0.85 - offset, observed_rate: 0.78 },
];
const curve = [0, 0.5, 1].map((t, i) => ({
  t_high: t, below_t_low: false, auto_accepted: 40 - 10 * i, needs_review: 7 + 3 * i, no_action: 13 + 7 * i,
  coverage: 0.9 - 0.2 * i, wrong_link_share: 0.04 * (i + 1), wrong_link_upper: 0.1 * (i + 1), missed_corrections_dismissed: 1,
}));
const policy = {
  alpha: 0.02, beta: 0.05, alpha_is_proposal: true, beta_is_proposal: true, t_high: 0.5, t_low: 0.1,
  coverage: interval(0.7, 0.6, 0.8), review_load: interval(0.1, 0.05, 0.2), wrong_link_share: interval(0.08, 0.02, 0.12),
  n: 60, model_version: 'v1', notes: [], curve,
};
const fitted = { ece: interval(0.043, 0.021, 0.071), brier: interval(0.112, 0.09, 0.14), reliability: bins(0) };
const handweighted = { ece: interval(0.187, 0.15, 0.22), brier: interval(0.231, 0.2, 0.26), reliability: bins(0.05) };
const calibration = {
  available: true, source: { kind: 'file', name: 'calibration_2024_M2.json' }, year: 2024, masking: 'M2',
  prompt_version: 'v2', n: 60, fitted, handweighted, policy,
};
const summary = {
  title: 'Record integrity', link: '/app/integrity',
  stats: [
    { label: 'Awaiting review', value: 321, hint: 'policy on the 2024 benchmark sends 12.5% of pairs to review' },
    { label: 'Linked by citation', value: 17 },
    { label: 'Linked automatically', value: 88 },
    { label: 'Decided by reviewers', value: 4 },
  ],
};

function mockOk(cal = calibration) {
  integrityAPI.summary.mockResolvedValue({ data: summary });
  integrityAPI.calibration.mockResolvedValue({ data: cal });
}

describe('IntegrityDashboard', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    vi.spyOn(console, 'error').mockImplementation(() => {});
    window.matchMedia = (query) => ({ matches: false, media: query, addEventListener() {}, removeEventListener() {} });
    globalThis.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
  });

  it('shows loading placeholders first', () => {
    integrityAPI.summary.mockReturnValue(new Promise(() => {}));
    integrityAPI.calibration.mockReturnValue(new Promise(() => {}));
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    expect(screen.getByRole('heading', { name: 'Record integrity' })).toBeInTheDocument();
    expect(screen.getAllByRole('status').length).toBeGreaterThan(0);
  });

  it('shows a failure as an error with retry, not as empty', async () => {
    integrityAPI.summary.mockRejectedValueOnce(new Error('boom')).mockResolvedValue({ data: summary });
    integrityAPI.calibration.mockResolvedValue({ data: calibration });
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    const alert = await screen.findByRole('alert');
    expect(screen.queryByText(/not computed yet/)).not.toBeInTheDocument();
    fireEvent.click(within(alert).getByRole('button', { name: 'Try again' }));
    expect(await screen.findByText('Awaiting review')).toBeInTheDocument();
    expect(integrityAPI.summary).toHaveBeenCalledTimes(2);
  });

  it('shows a calibration failure as an error and keeps the counters', async () => {
    integrityAPI.summary.mockResolvedValue({ data: summary });
    integrityAPI.calibration.mockRejectedValue(new Error('boom'));
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    expect(await screen.findByRole('alert')).toBeInTheDocument();
    expect(screen.getByRole('list', { name: 'Record integrity counts' })).toBeInTheDocument();
  });

  it('explains an uncomputed calibration and names the command', async () => {
    mockOk({ available: false });
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    expect(await screen.findByText('Fitted confidence not computed yet')).toBeInTheDocument();
    expect(screen.getByText(/python -m integrity\.calibrate/)).toBeInTheDocument();
    expect(screen.queryByText(/Reliability/)).not.toBeInTheDocument();
  });

  it('renders the counters and method mix from the summary values', async () => {
    mockOk();
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    const counters = await screen.findByRole('list', { name: 'Record integrity counts' });
    expect(within(counters).getByText('321')).toBeInTheDocument();
    expect(within(counters).getByText(summary.stats[0].hint)).toBeInTheDocument();
    const mix = screen.getByRole('list', { name: 'Link method counts' });
    expect(within(mix).getByText('Linked by citation: 17')).toBeInTheDocument();
    expect(within(mix).getByText('Linked automatically: 88')).toBeInTheDocument();
    expect(within(mix).getByText('Decided by reviewers: 4')).toBeInTheDocument();
    expect(screen.getByText(/n=109 records/)).toBeInTheDocument();
  });

  it('plots both reliability series and prints each metric with its interval', async () => {
    mockOk();
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    const figure = (await screen.findByRole('figure', { name: /Reliability/ }));
    expect(within(figure).getAllByText('Fitted confidence').length).toBeGreaterThan(0);
    expect(within(figure).getAllByText('Hand-weighted score').length).toBeGreaterThan(0);
    expect(within(figure).getByText(/2024 selection year, not a test result · n=60 pairs/)).toBeInTheDocument();
    expect(screen.getByText('0.043 (95% interval 0.021 to 0.071)')).toBeInTheDocument();
    expect(screen.getByText('0.112 (95% interval 0.090 to 0.140)')).toBeInTheDocument();
    expect(screen.getByText('0.187 (95% interval 0.150 to 0.220)')).toBeInTheDocument();
    expect(screen.getByText('0.231 (95% interval 0.200 to 0.260)')).toBeInTheDocument();
    expect(screen.queryByText(/fitted probability|hand-weighted probability/i)).not.toBeInTheDocument();
    // the table lists the saved bin means exactly, empty bins left out
    expect(within(figure).getAllByText('15.0%').length).toBeGreaterThan(0);
  });

  it('offers the top-candidate block as the headline when the response has one', async () => {
    mockOk({ ...calibration, as_staging_scores_them: { n: 20, fitted: { ...fitted, ece: interval(0.05, 0.03, 0.09) }, handweighted } });
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    expect(await screen.findByRole('figure', { name: /pairs staging would score \(top candidate\)/ })).toBeInTheDocument();
    expect(screen.getByText('0.050 (95% interval 0.030 to 0.090)')).toBeInTheDocument();
    expect(screen.getByText(/n=20 pairs/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'All pairs' }));
    expect(screen.getByRole('figure', { name: /all candidate pairs/ })).toBeInTheDocument();
    expect(screen.getByText('0.043 (95% interval 0.021 to 0.071)')).toBeInTheDocument();
  });

  it('moves the shown counts with the threshold slider and starts at the chosen t_high', async () => {
    mockOk();
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    const slider = await screen.findByRole('slider');
    expect(slider).toHaveValue('1');
    const facts = screen.getByRole('list', { hidden: true, name: 'Policy settings' });
    expect(facts).toBeInTheDocument();
    const outcomes = () => screen.getByLabelText('Outcomes at the selected threshold');
    expect(within(outcomes()).getByText('30')).toBeInTheDocument();
    fireEvent.change(slider, { target: { value: '0' } });
    expect(within(outcomes()).getByText('40')).toBeInTheDocument();
    expect(within(outcomes()).getByText('7')).toBeInTheDocument();
    expect(within(outcomes()).getByText('90.0%')).toBeInTheDocument();
    expect(within(outcomes()).getByText('4.0%')).toBeInTheDocument();
    expect(within(outcomes()).getByText('10.0%')).toBeInTheDocument();
  });

  it('marks alpha and beta as proposals and keeps live and benchmark counts apart', async () => {
    mockOk();
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    const settings = await screen.findByRole('list', { name: 'Policy settings' });
    const alpha = within(settings).getByText(/alpha 0\.02/);
    expect(within(alpha).getByText('proposal')).toBeInTheDocument();
    const before = screen.getByText('Live queue now').closest('div');
    expect(within(before).getByText('321')).toBeInTheDocument();
    const after = screen.getByText('Sent to review at this threshold').closest('div');
    expect(within(after).getByText('10')).toBeInTheDocument();
    expect(within(after).getByText(/2024 benchmark pairs, not a forecast/)).toBeInTheDocument();
  });

  it('does not call alpha a proposal when the response does not say so', async () => {
    mockOk({ ...calibration, policy: { ...policy, alpha_is_proposal: false, beta_is_proposal: false } });
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    await screen.findByRole('list', { name: 'Policy settings' });
    expect(screen.queryByText('proposal')).not.toBeInTheDocument();
  });

  it('types no numbers of its own: a different fixture shows different numbers', async () => {
    integrityAPI.summary.mockResolvedValue({ data: { ...summary, stats: summary.stats.map((s) => ({ ...s, value: s.value + 1000 })) } });
    integrityAPI.calibration.mockResolvedValue({ data: calibration });
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    const counters = await screen.findByRole('list', { name: 'Record integrity counts' });
    expect(within(counters).getByText('1,321')).toBeInTheDocument();
    expect(screen.queryByText('494')).not.toBeInTheDocument();
  });

  it('labels a held-out result when the response says so', async () => {
    mockOk({ ...calibration, year: 2025, test_result: true });
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    const figure = await screen.findByRole('figure', { name: /Reliability/ });
    await waitFor(() => expect(within(figure).getByText(/2025 held-out test result/)).toBeInTheDocument());
  });

  it('shows both thresholds, the operating point and the notes the response sends', async () => {
    const note = 'one-sided 95% upper bound on the wrong-link share 10.0%: not within alpha (3 wrong of 75 accepted)';
    mockOk({
      ...calibration, year: 2025, test_result: true,
      policy: { ...policy, alpha: 0.03, alpha_is_proposal: false, beta_is_proposal: false, operating_point: 'alpha_0.03', notes: [note] },
    });
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    const settings = await screen.findByRole('list', { name: 'Policy settings' });
    expect(within(settings).getByText(/alpha 0\.03/)).toBeInTheDocument();
    expect(within(settings).getByText('chosen t_low 0.1')).toBeInTheDocument();
    expect(within(settings).getByText('operating point alpha_0.03')).toBeInTheDocument();
    expect(within(screen.getByRole('list', { name: 'Policy notes' })).getByText(note)).toBeInTheDocument();
  });

  it('links to the review workbench', async () => {
    integrityAPI.summary.mockReturnValue(new Promise(() => {}));
    integrityAPI.calibration.mockReturnValue(new Promise(() => {}));
    render(<MemoryRouter><IntegrityDashboard /></MemoryRouter>);
    expect(screen.getByRole('link', { name: 'Open review workbench' })).toHaveAttribute('href', '/app/integrity/review');
  });
});
