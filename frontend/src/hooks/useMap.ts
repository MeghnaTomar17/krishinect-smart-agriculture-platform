import { useCallback, useEffect, useState } from 'react';
import { getErrorMessage } from '../services/api';
import { fieldService } from '../services/fieldService';
import { mapService } from '../services/mapService';
import type { FarmLocationCreatePayload, GeoJSONFeature } from '../types/map';

export function useMap() {
  const [farms, setFarms] = useState<GeoJSONFeature[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [pages, setPages] = useState(0);
  const [total, setTotal] = useState(0);

  const loadPage = useCallback(async (pageNumber: number) => {
    setLoading(true);
    setError(null);
    try {
      const data = await mapService.listFarms(pageNumber);
      setFarms(data.features);
      setPages(data.pages);
      setTotal(data.total);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  const refresh = useCallback(() => loadPage(page), [loadPage, page]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const createFarm = useCallback(
    async (payload: FarmLocationCreatePayload) => {
      const feature = await mapService.createFarm(payload);
      setPage(1);
      await loadPage(1);
      return feature;
    },
    [loadPage],
  );

  const updateFarm = useCallback(
    async (farmId: string, payload: Partial<FarmLocationCreatePayload> & { revision: number }) => {
      const { geojson, ...changes } = payload;
      const feature = await fieldService.updateField(farmId, { ...changes, ...(geojson ? { geometry: geojson.geometry } : {}) });
      await loadPage(page);
      return feature;
    },
    [loadPage, page],
  );

  const deleteFarm = useCallback(
    async (farmId: string) => {
      await mapService.deleteFarm(farmId);
      const nextPage = page > 1 && farms.length === 1 ? page - 1 : page;
      if (nextPage !== page) setPage(nextPage);
      await loadPage(nextPage);
    },
    [farms.length, loadPage, page],
  );

  const importFarms = async (features: Parameters<typeof mapService.importFarms>[0]) => {
    const result = await mapService.importFarms(features);
    setPage(1);
    await loadPage(1);
    return result;
  };

  return {
    farms,
    loading,
    error,
    refresh,
    page,
    pages,
    total,
    setPage,
    createFarm,
    updateFarm,
    deleteFarm,
    importFarms,
  };
}
