import React from 'react';
import { act, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import ReviewWorkbench from '../features/integrity/ReviewWorkbench';
import { integrityAPI } from '../features/integrity/api';
import { maintenanceAPI } from '../api/client';

const auth = vi.hoisted(() => ({
  user: { id: 'u1', role: 'supervisor' },
  hasRole: (...roles) => roles.includes(auth.user.role),
}));

vi.mock('../context/AuthContext', () => ({ useAuth: () => auth }));
vi.mock('../features/integrity/api', () => ({ integrityAPI: { queuePage: vi.fn() } }));
vi.mock('../api/client', () => ({
  maintenanceAPI: { accept: vi.fn(), reject: vi.fn(), getRecord: vi.fn(), reviewQueue: vi.fn() },
}));

const report = (id, extra = {}) => ({
  record_id: id, asset_id: 'a1', tail_number: 'N100', submitted_at: null, occurred_at: '2024-03-01',
  part_name: 'PUMP', jasc_code: '2910', part_location: 'LEFT', part_condition: 'WORN', text: `text ${id}`, ...extra,
});
const item = (id, extra = {}) => ({
  ...report(id), label: 'supersedes', rationale: `why ${id}`, method: 'model', score: 0.52,
  score_kind: 'calibrated', model_version: 'v7', prior: report(`${id}-old`, { part_name: 'VALVE', part_location: 'LEFT' }),
  prior_source: 'stored', changed_fields: [{ field: 'part_name', prior: 'VALVE', new: 'PUMP' }], ...extra,
});
const page = (items, next = null, total = items.length) => ({ data: { items, next_cursor: next, total } });

function deferred() {
  let resolve; let reject;
  const promise = new Promise((res, rej) => { resolve = res; reject = rej; });
  return { promise, resolve, reject };
}

async function mount() {
  render(<ReviewWorkbench />);
  await screen.findByRole('region', { name: 'Review workbench' });
}
const selectedId = () => document.querySelector('[aria-current="true"]')?.dataset.recordId;

describe('ReviewWorkbench', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    auth.user = { id: 'u1', role: 'supervisor' };
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  it('lists items in the order the server sent and shows the total', async () => {
    integrityAPI.queuePage.mockResolvedValue(page([item('R3'), item('R1'), item('R2')], null, 3));
    await mount();
    const ids = [...document.querySelectorAll('[data-record-id]')].map((b) => b.dataset.recordId);
    expect(ids).toEqual(['R3', 'R1', 'R2']);
    expect(screen.getByTestId('queue-count')).toHaveTextContent('Showing 3 of 3');
  });

  it('loads more with the cursor and appends', async () => {
    integrityAPI.queuePage
      .mockResolvedValueOnce(page([item('R1')], 'c1', 2))
      .mockResolvedValueOnce(page([item('R2')], null, 2));
    await mount();
    fireEvent.click(screen.getByRole('button', { name: 'Load more' }));
    await waitFor(() => expect(document.querySelectorAll('[data-record-id]')).toHaveLength(2));
    expect(integrityAPI.queuePage).toHaveBeenLastCalledWith('c1');
    expect(screen.queryByRole('button', { name: 'Load more' })).toBeNull();
  });

  it('shows both reports with the changed field highlighted and the score kind', async () => {
    integrityAPI.queuePage.mockResolvedValue(page([item('R1')]));
    await mount();
    const fresh = screen.getByTestId('new-report');
    expect(within(fresh).getByText('VALVE → PUMP')).toBeInTheDocument();
    expect(fresh.querySelectorAll('[data-changed="true"]')).toHaveLength(1);
    expect(within(screen.getByTestId('prior-report')).getByText('VALVE')).toBeInTheDocument();
    expect(screen.getByText('fitted confidence 0.52')).toBeInTheDocument();
    expect(screen.getByText('why R1')).toBeInTheDocument();
    expect(screen.getByText('v7')).toBeInTheDocument();
  });

  it('calls a hand-weighted figure a score and offers no accept without a prior', async () => {
    integrityAPI.queuePage.mockResolvedValue(
      page([item('R1', { prior: null, prior_source: 'none', changed_fields: [], score_kind: 'handweighted' })]),
    );
    await mount();
    expect(screen.getByText('hand-weighted score 0.52')).toBeInTheDocument();
    expect(screen.getByText(/No stored prior/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Accept' })).toBeNull();
    expect(screen.getByRole('button', { name: 'Reject' })).toBeInTheDocument();
  });

  it('removes the item only after the accept promise resolves', async () => {
    integrityAPI.queuePage.mockResolvedValue(page([item('R1'), item('R2')]));
    const call = deferred();
    maintenanceAPI.accept.mockReturnValue(call.promise);
    await mount();
    fireEvent.click(screen.getByRole('button', { name: 'Accept' }));
    expect(maintenanceAPI.accept).toHaveBeenCalledWith('R1', '');
    expect(document.querySelector('[data-record-id="R1"]')).not.toBeNull();
    await act(async () => { call.resolve({ data: {} }); });
    await waitFor(() => expect(document.querySelector('[data-record-id="R1"]')).toBeNull());
    expect(selectedId()).toBe('R2');
    expect(screen.getByTestId('queue-count')).toHaveTextContent('Showing 1 of 1');
  });

  it('keeps the item and shows the error when the server refuses', async () => {
    integrityAPI.queuePage.mockResolvedValue(page([item('R1')]));
    maintenanceAPI.accept.mockRejectedValue({ response: { data: { detail: 'Already decided' } } });
    await mount();
    fireEvent.click(screen.getByRole('button', { name: 'Accept' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Already decided');
    expect(document.querySelector('[data-record-id="R1"]')).not.toBeNull();
  });

  it('needs a note to reject, then removes the item once confirmed', async () => {
    integrityAPI.queuePage.mockResolvedValue(page([item('R1')]));
    maintenanceAPI.reject.mockResolvedValue({ data: {} });
    await mount();
    fireEvent.click(screen.getByRole('button', { name: 'Reject' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('note is required');
    expect(maintenanceAPI.reject).not.toHaveBeenCalled();
    fireEvent.change(screen.getByLabelText('Review note'), { target: { value: 'wrong part' } });
    fireEvent.click(screen.getByRole('button', { name: 'Reject' }));
    await waitFor(() => expect(maintenanceAPI.reject).toHaveBeenCalledWith('R1', 'wrong part'));
    expect(await screen.findByText('Nothing awaiting review')).toBeInTheDocument();
  });

  it('moves the selection with the keys only while focus is in the workbench', async () => {
    integrityAPI.queuePage.mockResolvedValue(page([item('R1'), item('R2'), item('R3')]));
    await mount();
    expect(selectedId()).toBe('R1');
    fireEvent.keyDown(document.body, { key: 'j' });
    expect(selectedId()).toBe('R1');
    const first = document.querySelector('[data-record-id="R1"]');
    fireEvent.keyDown(first, { key: 'j' });
    expect(selectedId()).toBe('R2');
    fireEvent.keyDown(first, { key: 'ArrowDown' });
    expect(selectedId()).toBe('R3');
    fireEvent.keyDown(first, { key: 'k' });
    expect(selectedId()).toBe('R2');
    fireEvent.keyDown(screen.getByLabelText('Review note'), { key: 'j' });
    expect(selectedId()).toBe('R2');
  });

  it('never accepts on a bare key; Alt+A asks first, and Alt+R focuses the note', async () => {
    integrityAPI.queuePage.mockResolvedValue(page([item('R1')]));
    maintenanceAPI.accept.mockResolvedValue({ data: {} });
    await mount();
    const first = document.querySelector('[data-record-id="R1"]');
    fireEvent.keyDown(first, { key: 'a', code: 'KeyA' });
    expect(maintenanceAPI.accept).not.toHaveBeenCalled();
    fireEvent.keyDown(first, { key: 'å', code: 'KeyA', altKey: true });
    expect(maintenanceAPI.accept).not.toHaveBeenCalled();
    const dialog = await screen.findByRole('dialog');
    fireEvent.click(within(dialog).getByRole('button', { name: 'Accept' }));
    await waitFor(() => expect(maintenanceAPI.accept).toHaveBeenCalledTimes(1));
  });

  it('Alt+R moves focus to the note box', async () => {
    integrityAPI.queuePage.mockResolvedValue(page([item('R1')]));
    await mount();
    fireEvent.keyDown(document.querySelector('[data-record-id="R1"]'), { key: '®', code: 'KeyR', altKey: true });
    expect(screen.getByLabelText('Review note')).toHaveFocus();
  });

  it('hides accept and reject from technicians', async () => {
    auth.user = { id: 'u2', role: 'technician' };
    integrityAPI.queuePage.mockResolvedValue(page([item('R1')]));
    await mount();
    expect(screen.queryByRole('button', { name: 'Accept' })).toBeNull();
    expect(screen.getByText(/Supervisor or administrator access/)).toBeInTheDocument();
  });

  it('never calls the record endpoint that can run the model', async () => {
    integrityAPI.queuePage.mockResolvedValue(page([item('R1'), item('R2')]));
    await mount();
    fireEvent.click(document.querySelector('[data-record-id="R2"]'));
    expect(maintenanceAPI.getRecord).not.toHaveBeenCalled();
  });

  it('shows empty and failure states differently', async () => {
    integrityAPI.queuePage.mockResolvedValue(page([]));
    const { unmount } = render(<ReviewWorkbench />);
    expect(await screen.findByText('Nothing awaiting review')).toBeInTheDocument();
    unmount();
    integrityAPI.queuePage.mockRejectedValue(new Error('boom'));
    render(<ReviewWorkbench />);
    expect(await screen.findByText(/Could not load the review queue/)).toBeInTheDocument();
    expect(screen.queryByText('Nothing awaiting review')).toBeNull();
  });
});
