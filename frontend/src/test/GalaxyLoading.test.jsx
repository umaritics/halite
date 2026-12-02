import React from 'react';
import { act, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import GalaxyLoading, { GALAXY_LOADING_MESSAGES } from '../features/graph/GalaxyLoading';

describe('GalaxyLoading', () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it('rotates status copy about every 3.5 seconds', () => {
    render(<GalaxyLoading />);
    expect(screen.getByRole('status')).toHaveTextContent(GALAXY_LOADING_MESSAGES[0]);
    act(() => {
      vi.advanceTimersByTime(3500);
    });
    expect(screen.getByRole('status')).toHaveTextContent(GALAXY_LOADING_MESSAGES[1]);
  });
});
