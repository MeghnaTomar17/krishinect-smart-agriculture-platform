import { act, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';

const cropServiceMock = vi.hoisted(() => ({ getCategories: vi.fn(), browseListings: vi.fn() }));
vi.mock('../../services/cropService', () => ({ cropService: cropServiceMock }));
vi.mock('../../services/api', () => ({ getErrorMessage: () => 'Marketplace API unavailable' }));

import CropListings from './CropListings';

const emptyPage = { items: [], total: 0, page: 1, page_size: 9, pages: 0 };

function renderPage() {
  return render(<MemoryRouter><CropListings /></MemoryRouter>);
}

describe('CropListings loading and error states', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    cropServiceMock.getCategories.mockResolvedValue([]);
  });

  it('announces loading, then displays the real empty result state', async () => {
    let resolveBrowse!: (page: typeof emptyPage) => void;
    cropServiceMock.browseListings.mockReturnValue(new Promise((resolve) => { resolveBrowse = resolve; }));
    renderPage();

    expect(screen.getByRole('status')).toHaveTextContent('Loading listings');
    await act(async () => resolveBrowse(emptyPage));
    expect(screen.getByRole('status')).toHaveTextContent('No active listings match these filters');
  });

  it('shows an API error and retries the listing request', async () => {
    cropServiceMock.browseListings
      .mockRejectedValueOnce(new Error('network failure'))
      .mockResolvedValueOnce(emptyPage);
    renderPage();

    expect(await screen.findByRole('alert')).toHaveTextContent('Marketplace API unavailable');
    await userEvent.setup().click(screen.getByRole('button', { name: 'Try again' }));

    expect(await screen.findByRole('status')).toHaveTextContent('No active listings match these filters');
    expect(cropServiceMock.browseListings).toHaveBeenCalledTimes(2);
  });
});
