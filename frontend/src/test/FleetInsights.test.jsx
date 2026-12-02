import React from 'react';
import { MemoryRouter } from 'react-router-dom';
import { render, screen, fireEvent, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import FleetInsights from '../features/integrity/FleetInsights';
import { integrityAPI } from '../features/integrity/api';

vi.mock('../features/integrity/api', () => ({ integrityAPI: { insights: vi.fn() } }));

const repeat = (tail, part, count) => ({ tail_number: tail, asset_id: `id-${tail}`, part_name: part, count, first: '2023-01-05', last: '2023-09-30' });
const response = (extra = {}) => ({
  label: 'descriptive, not a prediction', n_records: 321, n_aircraft: 4,
  date_range: { from: '2022-01-03', to: '2024-12-30' },
  by_month: [{ month: '2022-01', count: 3 }, { month: '2022-02', count: 0 }],
  by_ata_chapter: Array.from({ length: 18 }, (_, i) => ({ chapter: String(20 + i), count: 40 - i })),
  repeat_faults: [repeat('N2', 'Fuel pump', 5), repeat('N1', 'Starter', 3)],
  repeat_faults_total: 2,
  corrections: { linked_by_citation: 7, linked_automatically: 9, decided_by_reviewer: 2, total_corrected: 11 },
  records_without_date: 6, ...extra,
});

const show = () => render(<MemoryRouter><FleetInsights /></MemoryRouter>);

describe('FleetInsights', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    vi.spyOn(console, 'error').mockImplementation(() => {});
    window.matchMedia = (query) => ({ matches: false, media: query, addEventListener() {}, removeEventListener() {} });
    globalThis.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
  });

  it('shows loading placeholders first', () => {
    integrityAPI.insights.mockReturnValue(new Promise(() => {}));
    show();
    expect(screen.getByRole('heading', { name: 'Fleet insights' })).toBeInTheDocument();
    expect(screen.getAllByRole('status').length).toBeGreaterThan(0);
  });

  it('shows a failure as an error with retry, not as empty', async () => {
    integrityAPI.insights.mockRejectedValueOnce(new Error('boom')).mockResolvedValue({ data: response() });
    show();
    const alert = await screen.findByRole('alert');
    expect(screen.queryByText('No service records yet')).not.toBeInTheDocument();
    fireEvent.click(within(alert).getByRole('button', { name: 'Try again' }));
    expect(await screen.findByText('Faults by month')).toBeInTheDocument();
    expect(integrityAPI.insights).toHaveBeenCalledTimes(2);
  });

  it('shows an empty state when there are no records', async () => {
    integrityAPI.insights.mockResolvedValue({ data: response({ n_records: 0, by_month: [], by_ata_chapter: [], repeat_faults: [], repeat_faults_total: 0, date_range: { from: null, to: null } }) });
    show();
    expect(await screen.findByText('No service records yet')).toBeInTheDocument();
    expect(screen.queryByText('Faults by month')).not.toBeInTheDocument();
  });

  it('captions every chart and table with the descriptive label, date range and n', async () => {
    integrityAPI.insights.mockResolvedValue({ data: response() });
    show();
    await screen.findByText('Faults by month');
    expect(screen.getByRole('note')).toHaveTextContent('Descriptive, not a prediction');
    const captions = screen.getAllByText('Descriptive, not a prediction · 2022-01-03 to 2024-12-30 · n=321 records');
    expect(captions).toHaveLength(4);
    expect(screen.getByText('Faults by ATA chapter')).toBeInTheDocument();
    expect(screen.getByText(/Top 15 chapters and 3 more/)).toBeInTheDocument();
    expect(screen.getByText(/315 records with a date shown; 6 without a date left out/i)).toBeInTheDocument();
  });

  it('lists repeat faults in server order and counters from the response', async () => {
    integrityAPI.insights.mockResolvedValue({ data: response() });
    show();
    const table = await screen.findByRole('table');
    const rows = within(table).getAllByRole('row').slice(1).map((row) => row.textContent);
    expect(rows[0]).toContain('N2');
    expect(rows[0]).toContain('Fuel pump');
    expect(rows[1]).toContain('N1');
    expect(screen.queryByText(/Showing/)).not.toBeInTheDocument();
    expect(screen.getByText('Records corrected by a newer record').nextSibling).toHaveTextContent('11');
  });

  it('says when the repeat list is capped', async () => {
    integrityAPI.insights.mockResolvedValue({ data: response({ repeat_faults_total: 73 }) });
    show();
    expect(await screen.findByText('Showing 2 of 73')).toBeInTheDocument();
  });

  it('shows the empty message when no part repeated', async () => {
    integrityAPI.insights.mockResolvedValue({ data: response({ repeat_faults: [], repeat_faults_total: 0 }) });
    show();
    expect(await screen.findByText('No part failed 3 or more times on one aircraft within a year.')).toBeInTheDocument();
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
  });
});
