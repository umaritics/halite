import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { PageHeader } from '../components/ui';
import AcceptInvite from '../features/auth/AcceptInvite';
import QuickDiagnose from '../features/investigation/QuickDiagnose';
import AssetHistory from '../features/assets/AssetHistory';
import HomePage from '../features/home/HomePage';
import { ThemeProvider } from '../context/ThemeContext';

const auth = vi.hoisted(() => ({
  status: 'authenticated',
  isAuthenticated: true,
  user: { id: 'u1', organization_id: 'org1', role: 'technician', full_name: 'T', email: 't@x.test' },
  acceptInvite: vi.fn(),
  hasRole: () => false,
}));

vi.mock('../context/AuthContext', () => ({ useAuth: () => auth }));
vi.mock('../api/client', async () => {
  const actual = await vi.importActual('../api/client');
  return {
    ...actual,
    authAPI: { verifyInvite: vi.fn().mockResolvedValue({ data: { organization_name: 'Org', email: 'a@b.test', role: 'technician' } }) },
    maintenanceAPI: {
      ...actual.maintenanceAPI,
      assetHistory: vi.fn().mockResolvedValue({
        data: { count: 1, records: [{ record_id: 'R1', asset_key: 'N813SK', occurred_at: '2025-01-01', part_name: 'LIGHT', status: 'accepted' }] },
      }),
    },
  };
});
vi.mock('../features/investigation/api', () => ({
  sessionsAPI: {
    assets: vi.fn().mockResolvedValue({ data: [] }),
    list: vi.fn().mockResolvedValue({ data: { items: [] } }),
  },
}));

describe('Header theme toggle across screens', () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.classList.remove('dark');
  });

  it('renders in PageHeader under ThemeProvider and switches dark/light theme', () => {
    render(
      <ThemeProvider>
        <PageHeader title="Dashboard" description="Test" />
      </ThemeProvider>,
    );
    expect(document.documentElement.classList.contains('dark')).toBe(true);
    const btn = screen.getByRole('button', { name: 'Toggle theme' });
    fireEvent.click(btn);
    expect(document.documentElement.classList.contains('dark')).toBe(false);
    expect(localStorage.getItem('halite-theme')).toBe('light');
    fireEvent.click(btn);
    expect(document.documentElement.classList.contains('dark')).toBe(true);
  });

  it('does not crash PageHeader when rendered without ThemeProvider', () => {
    render(<PageHeader title="Isolated" />);
    expect(screen.getByRole('heading', { name: 'Isolated' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Toggle theme' })).toBeNull();
  });

  it('shows the theme toggle in AcceptInvite, QuickDiagnose, HomePage, and AssetHistory headers', async () => {
    const { unmount } = render(
      <ThemeProvider>
        <MemoryRouter initialEntries={['/accept-invite?token=abc']}>
          <AcceptInvite />
        </MemoryRouter>
      </ThemeProvider>,
    );
    expect(screen.getByRole('button', { name: 'Toggle theme' })).toBeInTheDocument();
    unmount();

    const qd = render(
      <ThemeProvider>
        <MemoryRouter>
          <QuickDiagnose />
        </MemoryRouter>
      </ThemeProvider>,
    );
    expect(screen.getByRole('button', { name: 'Toggle theme' })).toBeInTheDocument();
    qd.unmount();

    const hp = render(
      <ThemeProvider>
        <MemoryRouter>
          <HomePage />
        </MemoryRouter>
      </ThemeProvider>,
    );
    expect(screen.getByRole('button', { name: 'Toggle theme' })).toBeInTheDocument();
    hp.unmount();

    render(
      <ThemeProvider>
        <MemoryRouter initialEntries={['/app/asset-history/a1']}>
          <Routes>
            <Route path="/app/asset-history/:assetId" element={<AssetHistory />} />
          </Routes>
        </MemoryRouter>
      </ThemeProvider>,
    );
    await waitFor(() => expect(screen.getByText('N813SK')).toBeInTheDocument());
    expect(screen.getByRole('button', { name: 'Toggle theme' })).toBeInTheDocument();
  });
});
