import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { Pagination } from '../components/ui';
import HomePage from '../features/home/HomePage';
import Assets from '../features/assets/Assets';
import AssetHistory from '../features/assets/AssetHistory';
import api, { healthAPI, maintenanceAPI } from '../api/client';
import { sessionsAPI } from '../features/investigation/api';
import { evaluationAPI } from '../features/evaluation/api';
import { integrityAPI } from '../features/integrity/api';

const auth = vi.hoisted(() => ({
  user: { id: 'u1', organization_id: 'org1', role: 'technician', full_name: 'Ali', email: 'ali@x.test' },
  hasRole: (...roles) => roles.includes(auth.user.role),
}));

vi.mock('../context/AuthContext', () => ({ useAuth: () => auth }));
vi.mock('../api/client', () => ({
  default: { get: vi.fn() },
  healthAPI: { check: vi.fn() },
  maintenanceAPI: {
    assets: vi.fn(),
    assetHistory: vi.fn(),
  },
}));
vi.mock('../features/investigation/api', () => ({
  sessionsAPI: {
    list: vi.fn(),
  },
}));
vi.mock('../features/evaluation/api', () => ({
  evaluationAPI: {
    summary: vi.fn(),
  },
}));
vi.mock('../features/integrity/api', () => ({
  integrityAPI: {
    insights: vi.fn(),
  },
}));

describe('Pagination component', () => {
  it('stays hidden when total fits in one page', () => {
    const { container } = render(
      <Pagination page={1} pageSize={10} total={8} onPageChange={vi.fn()} />,
    );
    expect(container).toBeEmptyDOMElement();
  });

  it('renders range and page buttons and invokes onPageChange', () => {
    const onPageChange = vi.fn();
    render(<Pagination page={1} pageSize={10} total={25} onPageChange={onPageChange} itemLabel="records" />);
    expect(screen.getByText('1–10')).toBeInTheDocument();
    expect(screen.getByText('25')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Page 2' }));
    expect(onPageChange).toHaveBeenCalledWith(2);
    fireEvent.click(screen.getByRole('button', { name: 'Next page' }));
    expect(onPageChange).toHaveBeenCalledWith(2);
  });
});

describe('Role-based HomePage dashboard', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    sessionsAPI.list.mockResolvedValue({ data: { items: [] } });
    integrityAPI.insights.mockResolvedValue({ data: null });
    evaluationAPI.summary.mockResolvedValue({
      data: { stats: [{ label: 'Best 2025 Top-1', value: '20.6%' }] },
    });
    healthAPI.check.mockResolvedValue({
      data: { graph_mode: 'neo4j', llm_mode: 'live', model: 'phi4-mini', maintenance_record_count: 2079, auth_db_mode: 'postgresql' },
    });
    api.get.mockImplementation((path) => {
      if (path === '/integrity/summary') {
        return Promise.resolve({
          data: { title: 'Record integrity', link: '/app/integrity', stats: [{ label: 'Awaiting review', value: 14 }] },
        });
      }
      if (path === '/retrieval/summary') {
        return Promise.resolve({
          data: { title: 'Retrieval and ranking', link: '/app/search', stats: [{ label: 'Active ranker', value: 'hybrid_rrf' }] },
        });
      }
      return Promise.resolve({
        data: { title: 'Investigation sessions', link: '/app/investigations', stats: [{ label: 'Open', value: 3 }] },
      });
    });
  });

  it('renders technician workflow actions and recent investigations', async () => {
    auth.user = { id: 'u1', organization_id: 'org1', role: 'technician', full_name: 'Tariq' };
    render(
      <MemoryRouter>
        <HomePage />
      </MemoryRouter>,
    );
    expect(await screen.findByRole('heading', { name: 'Technician workspace' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open investigations' })).toHaveAttribute('href', '/app/investigations');
    expect(screen.getByText('Welcome, Tariq')).toBeInTheDocument();
    expect(screen.getByText('Investigate an active fault')).toBeInTheDocument();
    expect(screen.getByText('Search historical evidence')).toBeInTheDocument();
    expect(screen.queryByText('Runtime health')).not.toBeInTheDocument();
  });

  it('renders supervisor command center with awaiting review count and team open investigations', async () => {
    auth.user = { id: 'u2', organization_id: 'org1', role: 'supervisor', full_name: 'Sana' };
    render(
      <MemoryRouter>
        <HomePage />
      </MemoryRouter>,
    );
    expect(await screen.findByRole('heading', { name: 'Supervisor command center' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open investigations' })).toHaveAttribute('href', '/app/investigations');
    expect(await screen.findByText(/14 records currently awaiting human review/)).toBeInTheDocument();
    expect(screen.getByText('Adjudicate review queue')).toBeInTheDocument();
    expect(screen.getByText('Open team investigations')).toBeInTheDocument();
    expect(screen.getByText('20.6%')).toBeInTheDocument();
  });

  it('renders admin control center with live runtime health', async () => {
    auth.user = { id: 'u3', organization_id: 'org1', role: 'admin', full_name: 'Umar' };
    render(
      <MemoryRouter>
        <HomePage />
      </MemoryRouter>,
    );
    expect(await screen.findByRole('heading', { name: 'Administrator control center' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Open investigations' })).toHaveAttribute('href', '/app/investigations');
    expect(screen.getByText('Manage members & invitations')).toBeInTheDocument();
    expect(await screen.findByText('Runtime health')).toBeInTheDocument();
    expect(screen.getByText('postgresql')).toBeInTheDocument();
  });
});

describe('Assets & AssetHistory pagination', () => {
  it('paginates Assets beyond 18 aircraft', async () => {
    auth.user = { id: 'u1', role: 'technician' };
    const many = Array.from({ length: 20 }, (_, i) => ({
      id: `a-${i + 1}`,
      tail_number: `N${String(i + 1).padStart(3, '0')}`,
      record_count: 20 - i,
    }));
    maintenanceAPI.assets.mockImplementation((params = {}) => {
      const limit = params.limit ?? 18;
      const offset = params.offset ?? 0;
      return Promise.resolve({
        data: {
          items: many.slice(offset, offset + limit),
          total: many.length,
          limit,
          offset,
        },
      });
    });
    render(
      <MemoryRouter>
        <Assets />
      </MemoryRouter>,
    );
    expect(await screen.findByText('N001')).toBeInTheDocument();
    expect(screen.queryByText('N019')).not.toBeInTheDocument();
    expect(screen.getByText('1–18')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: 'Next page' }));
    expect(await screen.findByText('N019')).toBeInTheDocument();
    expect(screen.queryByText('N001')).not.toBeInTheDocument();
  });

  it('paginates AssetHistory beyond 20 records and jumps to a hash-linked record page', async () => {
    const records = Array.from({ length: 25 }, (_, i) => ({
      record_id: `REC-${i + 1}`,
      asset_key: 'N813SK',
      occurred_at: `2025-01-${String(i + 1).padStart(2, '0')}`,
      part_name: `PART-${i + 1}`,
      status: 'accepted',
    }));
    maintenanceAPI.assetHistory.mockResolvedValue({ data: { count: 25, records } });
    render(
      <MemoryRouter initialEntries={['/app/asset-history/a1#REC-24']}>
        <Routes>
          <Route path="/app/asset-history/:assetId" element={<AssetHistory />} />
        </Routes>
      </MemoryRouter>,
    );
    await waitFor(() => expect(screen.getByText('PART-24')).toBeInTheDocument());
    expect(screen.queryByText('PART-1')).not.toBeInTheDocument();
  });
});
