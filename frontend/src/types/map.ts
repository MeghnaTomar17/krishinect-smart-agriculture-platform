export interface GeoJSONGeometry {
  type: 'Point' | 'Polygon' | 'MultiPolygon';
  coordinates: number[] | number[][] | number[][][] | number[][][][];
}

export interface GeoJSONFeature {
  type: 'Feature';
  id?: string;
  geometry: GeoJSONGeometry;
  properties: {
    id: string;
    name: string;
    area_hectares: number | null;
    revision?: number;
    created_at: string;
  };
}

export interface GeoJSONFeatureCollection {
  type: 'FeatureCollection';
  features: GeoJSONFeature[];
}

export interface GeoJSONFeaturePage extends GeoJSONFeatureCollection {
  page: number;
  page_size: number;
  total: number;
  pages: number;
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
