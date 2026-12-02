import React from 'react';
import { MemoryRouter } from 'react-router-dom';
import { render, screen, fireEvent, within, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import OpenCases from '../features/integrity/OpenCases';
import { integrityAPI } from '../features/integrity/api';

vi.mock('../features/integrity/api', () => ({ integrityAPI: { cases: vi.fn() } }));

const row = (id, extra = {}) => ({
  case_id: id, tail_number: `N-${id}`, status: 'open', member_count: 2,
  members: [{ record_id: id }, { record_id: `${id}-B` }],
  first_submitted: '2024-01-05T00:00:00+00:00', waiting_since: '2024-02-01T00:00:00+00:00',
  waiting_record_id: `${id}-B`, ...extra,
});
const page = (items, extra = {}) => ({
  data: {
    items, total: items.length, next: null, status: 'open',
    counts: { cases: items.length, open: items.length, closed: 0 },
    date_range: { from: '2024-01-05', to: '2024-03-01' }, ...extra,
  },
});
const show = () => render(<MemoryRouter><OpenCases /></MemoryRouter>);

describe('OpenCases', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  it('shows loading placeholders first', () => {
    integrityAPI.cases.mockReturnValue(new Promise(() => {}));
    show();
    expect(screen.getByRole('heading', { name: 'Open cases' })).toBeInTheDocument();
    expect(screen.getAllByRole('status').length).toBeGreaterThan(0);
  });

  it('renders the table with a caption stating n and the rule', async () => {
    integrityAPI.cases.mockResolvedValue(page([row('AAA111'), row('CCC333')]));
    show();
    expect(await screen.findByText('N-AAA111')).toBeInTheDocument();
    const table = screen.getByRole('table');
    expect(within(table).getByText('AAA111-B')).toBeInTheDocument();
    expect(within(table).getAllByText('2024-01-05')).toHaveLength(2);
    const note = screen.getByRole('note');
    expect(note).toHaveTextContent('n=2');
    expect(note).toHaveTextContent('A case is open when a report promised a supplemental and none cites it yet');
    expect(integrityAPI.cases).toHaveBeenCalledWith({ status: 'open', limit: 25, offset: 0 });
  });

  it('changing the filter changes the request', async () => {
    integrityAPI.cases.mockResolvedValue(page([row('AAA111')]));
    show();
    await screen.findByText('N-AAA111');
    fireEvent.change(screen.getByLabelText('Status'), { target: { value: 'all' } });
    await waitFor(() => expect(integrityAPI.cases).toHaveBeenLastCalledWith({ status: 'all', limit: 25, offset: 0 }));
  });

  it('loads more rows with the next offset', async () => {
    integrityAPI.cases
      .mockResolvedValueOnce(page([row('AAA111')], { next: 1, total: 2 }))
      .mockResolvedValueOnce(page([row('BBB222')], { next: null, total: 2 }));
    show();
    await screen.findByText('N-AAA111');
    fireEvent.click(screen.getByRole('button', { name: 'Load more' }));
    expect(await screen.findByText('N-BBB222')).toBeInTheDocument();
    expect(screen.getByText('N-AAA111')).toBeInTheDocument();
    expect(integrityAPI.cases).toHaveBeenLastCalledWith({ status: 'open', limit: 25, offset: 1 });
    expect(screen.queryByRole('button', { name: 'Load more' })).not.toBeInTheDocument();
  });

  it('shows an empty state when there are no open cases', async () => {
    integrityAPI.cases.mockResolvedValue(page([]));
    show();
    expect(await screen.findByText('No open cases')).toBeInTheDocument();
    expect(screen.queryByRole('table')).not.toBeInTheDocument();
  });

  it('shows a failure as an error with retry, not as empty', async () => {
    integrityAPI.cases.mockRejectedValueOnce(new Error('boom')).mockResolvedValue(page([row('AAA111')]));
    show();
    const alert = await screen.findByRole('alert');
    expect(screen.queryByText('No open cases')).not.toBeInTheDocument();
    fireEvent.click(within(alert).getByRole('button', { name: 'Try again' }));
    expect(await screen.findByText('N-AAA111')).toBeInTheDocument();
    expect(integrityAPI.cases).toHaveBeenCalledTimes(2);
  });
});
