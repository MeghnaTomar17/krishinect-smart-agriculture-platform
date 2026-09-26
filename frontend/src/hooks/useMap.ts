import { useCallback, useEffect, useState } from 'react';
import { getErrorMessage } from '../services/api';
import { mapService } from '../services/mapService';
import type { FarmLocationCreatePayload, GeoJSONFeature } from '../types/map';

export function useMap() {
  const [farms, setFarms] = useState<GeoJSONFeature[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await mapService.listFarms();
      setFarms(data.features);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const createFarm = useCallback(
    async (payload: FarmLocationCreatePayload) => {
      const feature = await mapService.createFarm(payload);
      await refresh();
      return feature;
    },
    [refresh],
  );

  const updateFarm = useCallback(
    async (farmId: string, payload: Partial<FarmLocationCreatePayload>) => {
      const feature = await mapService.updateFarm(farmId, payload);
      await refresh();
      return feature;
    },
    [refresh],
  );

  const deleteFarm = useCallback(
    async (farmId: string) => {
      await mapService.deleteFarm(farmId);
      await refresh();
    },
    [refresh],
  );

  return {
    farms,
    loading,
    error,
    refresh,
    createFarm,
    updateFarm,
    deleteFarm,
  };
}
