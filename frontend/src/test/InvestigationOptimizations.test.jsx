import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import HomePage from '../features/home/HomePage';
import InvestigationWorkspace from '../features/investigation/InvestigationWorkspace';
import { sessionsAPI } from '../features/investigation/api';
import {
  clearQueryCache,
  dedupeInFlight,
  getCached,
  invalidateScopePrefix,
  setCached,
  userScopeKey,
} from '../features/investigation/queryCache';
import api from '../api/client';

const auth = vi.hoisted(() => ({ user: null }));
vi.mock('../context/AuthContext', () => ({ useAuth: () => auth }));
vi.mock('../features/investigation/api', () => ({
  sessionsAPI: {
    get: vi.fn(),
    turn: vi.fn(),
    list: vi.fn(),
    experiments: vi.fn(),
    experimentsSummary: vi.fn(),
  },
}));
vi.mock('../features/integrity/api', () => ({ integrityAPI: { insights: vi.fn() } }));
vi.mock('../features/evaluation/api', () => ({ evaluationAPI: { summary: vi.fn(), overview: vi.fn() } }));
vi.mock('../api/client', () => ({ default: { get: vi.fn() }, healthAPI: { check: vi.fn() } }));

describe('In-memory queryCache & deduplication', () => {
  beforeEach(() => {
    clearQueryCache();
  });

  it('isolates cached entries by user scope and clears on sign-out/prefix invalidation', () => {
    const scopeA = userScopeKey({ id: 'u1', organization_id: 'org1', role: 'technician' });
    const scopeB = userScopeKey({ id: 'u2', organization_id: 'org1', role: 'technician' });
    setCached(scopeA, 'home:summary', [{ title: 'A' }]);
    setCached(scopeA, 'assets:200', [{ id: 'a1' }]);

    expect(getCached(scopeA, 'home:summary', 60_000)).toEqual({ hit: true, value: [{ title: 'A' }] });
    expect(getCached(scopeB, 'home:summary', 60_000)).toEqual({ hit: false, value: undefined });

    invalidateScopePrefix(scopeA, 'home:');
    expect(getCached(scopeA, 'home:summary', 60_000).hit).toBe(false);
    expect(getCached(scopeA, 'assets:200', 60_000).hit).toBe(true);

    clearQueryCache();
    expect(getCached(scopeA, 'assets:200', 60_000).hit).toBe(false);
  });

  it('deduplicates concurrent in-flight requests per scope and key', async () => {
    const calls = vi.fn().mockResolvedValue(['N813SK']);
    const [a, b] = await Promise.all([
      dedupeInFlight('u1:org:tech', 'assets:200', calls),
      dedupeInFlight('u1:org:tech', 'assets:200', calls),
    ]);
    expect(calls).toHaveBeenCalledTimes(1);
    expect(a).toEqual(['N813SK']);
    expect(b).toEqual(['N813SK']);
  });
});

describe('HomePage bandwidth optimization & isolated composer', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    clearQueryCache();
    auth.user = { id: 'u1', organization_id: 'org1', role: 'technician', full_name: 'Usman' };
    api.get.mockImplementation((path) => {
      if (path === '/sessions/summary') {
        return Promise.resolve({
          data: { title: 'Investigation sessions', link: '/app/investigations', stats: [{ label: 'Open', value: 1 }] },
        });
      }
      return Promise.reject(new Error('not needed'));
    });
    sessionsAPI.list.mockResolvedValue({ data: { items: [] } });
    sessionsAPI.experimentsSummary.mockResolvedValue({ data: { schema_version: 'investigation-results-v2', state: 'empty' } });
  });

  it('requests lightweight experimentsSummary instead of full experiments on HomePage', async () => {
    render(
      <MemoryRouter initialEntries={['/app/home']}>
        <HomePage />
      </MemoryRouter>,
    );
    await screen.findByText('Investigation sessions');
    await waitFor(() => expect(sessionsAPI.experimentsSummary).toHaveBeenCalledTimes(1));
    expect(sessionsAPI.experiments).not.toHaveBeenCalled();
  });

  it('sends observations via Enter and clears in-memory queryCache on sign-out', async () => {
    setCached(userScopeKey(auth.user), 'home:summary', [{ title: 'Cached' }]);
    sessionsAPI.get.mockResolvedValue({
      data: {
        id: 's1',
        user_id: 'u1',
        title: 'Test case',
        status: 'open',
        turn_count: 0,
        can_write: true,
        turns: [],
      },
    });
    sessionsAPI.turn.mockResolvedValue({
      data: {
        turn_id: 't1',
        turn_index: 1,
        reply: 'Pump check [REC1].',
        llm_status: 'unavailable',
        decision: 'abstain',
        policy_status: 'not_configured',
        ranked_checks: [],
        evidence: [],
        warnings: [],
      },
    });

    const view = render(
      <MemoryRouter initialEntries={['/app/investigations/s1']}>
        <Routes>
          <Route path="/app/investigations/:id" element={<InvestigationWorkspace />} />
        </Routes>
      </MemoryRouter>,
    );

    const input = await screen.findByLabelText('Symptom, observation or check result');
    fireEvent.click(screen.getByRole('button', { name: /Hydraulic pressure drop observed during taxi/i }));
    expect(input).toHaveValue('Hydraulic pressure drop observed during taxi with caution light illuminated.');

    fireEvent.keyDown(input, { key: 'Enter', shiftKey: false });
    await waitFor(() => expect(sessionsAPI.turn).toHaveBeenCalledTimes(1));
    expect(input).toHaveValue('');

    auth.user = null;
    view.rerender(
      <MemoryRouter initialEntries={['/app/investigations/s1']}>
        <Routes>
          <Route path="/app/investigations/:id" element={<InvestigationWorkspace />} />
        </Routes>
      </MemoryRouter>,
    );
    await waitFor(() =>
      expect(getCached('u1:org1:technician', 'home:summary', 60_000).hit).toBe(false),
    );
  });
});
