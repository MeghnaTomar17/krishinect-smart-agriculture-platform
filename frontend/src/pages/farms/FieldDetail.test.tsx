import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import FieldDetail from './FieldDetail';

const service = vi.hoisted(() => ({
  getField: vi.fn(), listFarms: vi.fn(), listCropCycles: vi.fn(), listSoilObservations: vi.fn(),
  listActivities: vi.fn(), listPredictions: vi.fn(), timeline: vi.fn(),
  setFieldArchived: vi.fn(),
}));
vi.mock('../../services/fieldService', () => ({ fieldService: service }));
vi.mock('../../services/api', () => ({ getErrorMessage: () => 'Field not found' }));

const field = {
  id: 'f1', farm_id: null, name: 'North plot', notes: null, geometry: { type: 'Polygon', coordinates: [] },
  area_sq_m: 4046.8564224, area_hectares: 0.4047, area_source: 'boundary', revision: 1,
  updated_at: '2026-12-27T08:00:00Z', archived_at: null,
};
const renderPage = () => render(
  <MemoryRouter initialEntries={['/fields/f1']}>
    <Routes><Route path="/fields/:fieldId" element={<FieldDetail />} /></Routes>
  </MemoryRouter>,
);

describe('FieldDetail', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    service.getField.mockResolvedValue(field);
    service.listFarms.mockResolvedValue({ items: [] });
    service.listCropCycles.mockResolvedValue([]);
    service.listSoilObservations.mockResolvedValue([]);
    service.listActivities.mockResolvedValue([]);
    service.listPredictions.mockResolvedValue({ items: [] });
    service.timeline.mockResolvedValue({ items: [], next_cursor: null });
    service.setFieldArchived.mockResolvedValue(undefined);
  });

  it('shows the area in farm units and carries the field into advice', async () => {
    renderPage();
    expect(await screen.findByRole('heading', { level: 1, name: 'North plot' })).toBeInTheDocument();
    expect(screen.getByText(/1 acres/)).toHaveTextContent('4,047 m²');
    expect(screen.getByRole('link', { name: 'Crop advice' })).toHaveAttribute('href', '/crop-recommendation?field_id=f1');
    const intelligence = screen.getByRole('region', { name: 'Field Intelligence' });
    expect(within(intelligence).getAllByRole('link')).toHaveLength(6);
    for (const [name, path] of [
      ['Fertilizer advice', '/fertilizer-recommendation'],
      ['Disease observations', '/disease-detection'],
      ['Historical yield reference', '/yield-prediction'],
      ['Soil moisture reference', '/irrigation-intelligence'],
      ['Field weather', '/weather'],
    ]) expect(within(intelligence).getByRole('link', { name })).toHaveAttribute('href', `${path}?field_id=f1`);
    expect(screen.getByRole('link', { name: 'Edit on map' })).toHaveAttribute('href', '/maps');
    expect(within(screen.getByRole('navigation', { name: 'Breadcrumb' })).getByRole('link')).toHaveAttribute('href', '/farms');
    expect(screen.getByText('No crop recorded for this field yet.')).toBeInTheDocument();
  });

  it('makes an archived field read-only', async () => {
    service.getField.mockResolvedValue({ ...field, archived_at: '2026-12-27T09:00:00Z' });
    renderPage();
    fireEvent.click(await screen.findByText('Manage field'));
    expect(screen.getByRole('button', { name: 'Restore field' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Add crop cycle' })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Crop advice' })).not.toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Edit on map' })).not.toBeInTheDocument();
  });

  it('requires archive confirmation from the management menu', async () => {
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
    try {
      renderPage();
      const menu = await screen.findByText('Manage field');
      expect(menu.closest('details')).not.toHaveAttribute('open');
      fireEvent.click(menu);
      fireEvent.click(screen.getByRole('button', { name: 'Archive field' }));
      expect(confirm).toHaveBeenCalledWith('Archive North plot? Its history is kept and you can restore it.');
      expect(service.setFieldArchived).not.toHaveBeenCalled();
      confirm.mockReturnValue(true);
      fireEvent.click(menu);
      fireEvent.click(screen.getByRole('button', { name: 'Archive field' }));
      await waitFor(() => expect(service.setFieldArchived).toHaveBeenCalledWith('f1', true));
    } finally {
      confirm.mockRestore();
    }
  });

  it('reports a field that cannot be loaded instead of showing empty records', async () => {
    service.getField.mockRejectedValue(new Error('404'));
    renderPage();
    expect(await screen.findByRole('alert')).toHaveTextContent('Field not found');
    expect(screen.queryByText('No crop recorded for this field yet.')).not.toBeInTheDocument();
  });
});
