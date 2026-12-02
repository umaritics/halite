import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import Assets from '../features/assets/Assets';
import { assetsAPI } from '../features/assets/api';
import { maintenanceAPI } from '../api/client';

const auth = vi.hoisted(() => ({
  user: { role: 'supervisor' },
  hasRole: (...roles) => roles.includes(auth.user.role),
}));

vi.mock('../context/AuthContext', () => ({ useAuth: () => auth }));
vi.mock('../features/assets/api', () => ({ assetsAPI: { register: vi.fn() } }));
vi.mock('../api/client', () => ({ maintenanceAPI: { assets: vi.fn() } }));

async function open() {
  render(<MemoryRouter><Assets /></MemoryRouter>);
  fireEvent.click(await screen.findByRole('button', { name: 'Register aircraft' }));
}
const fill = (tail) => fireEvent.change(screen.getByLabelText(/Tail number/), { target: { value: tail } });
const submit = () => fireEvent.click(screen.getByRole('button', { name: 'Register' }));

describe('Register aircraft', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    auth.user = { role: 'supervisor' };
    maintenanceAPI.assets.mockResolvedValue({ data: [] });
  });

  it('is hidden from technicians', async () => {
    auth.user = { role: 'technician' };
    render(<MemoryRouter><Assets /></MemoryRouter>);
    await screen.findByText('No assets yet');
    expect(screen.queryByRole('button', { name: 'Register aircraft' })).toBeNull();
  });

  it('registers on 201, shows success and refreshes the asset list', async () => {
    assetsAPI.register.mockResolvedValue({ status: 201, data: { id: 'a9', tail_number: 'N900' } });
    await open();
    fill(' n900 ');
    submit();
    expect(await screen.findByText('Registered N900.')).toBeInTheDocument();
    expect(assetsAPI.register).toHaveBeenCalledWith({ tail_number: 'n900', make: '', model: '', serial_number: '' });
    await waitFor(() => expect(maintenanceAPI.assets).toHaveBeenCalledTimes(2));
  });

  it('says the aircraft exists on 409', async () => {
    assetsAPI.register.mockRejectedValue({ response: { status: 409, data: { detail: 'x' } } });
    await open();
    fill('N900');
    submit();
    expect(await screen.findByRole('alert')).toHaveTextContent('An aircraft with this tail number already exists');
  });

  it('shows other errors inline', async () => {
    assetsAPI.register.mockRejectedValue({ response: { status: 500, data: { detail: 'Database down' } } });
    await open();
    fill('N900');
    submit();
    expect(await screen.findByRole('alert')).toHaveTextContent('Database down');
  });

  it('validates an empty tail number and spaces before sending', async () => {
    await open();
    submit();
    expect(screen.getByRole('alert')).toHaveTextContent('Enter a tail number');
    fill('N 900');
    submit();
    expect(screen.getByRole('alert')).toHaveTextContent('cannot contain spaces');
    expect(assetsAPI.register).not.toHaveBeenCalled();
  });
});
