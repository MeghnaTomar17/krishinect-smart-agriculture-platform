export interface GeoJSONGeometry {
  type: string;
  coordinates: number[] | number[][] | number[][][];
}

export interface GeoJSONFeature {
  type: 'Feature';
  id?: string;
  geometry: GeoJSONGeometry;
  properties: {
    id: string;
    name: string;
    area_hectares: number | null;
    created_at: string;
  };
}

export interface GeoJSONFeatureCollection {
  type: 'FeatureCollection';
  features: GeoJSONFeature[];
}

export interface FarmLocationCreatePayload {
  name: string;
  geojson: {
    type: 'Feature';
    geometry: GeoJSONGeometry;
    properties?: Record<string, unknown>;
  };
  area_hectares?: number;
}
