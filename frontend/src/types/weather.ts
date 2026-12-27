export interface WeatherDay {
  date: string;
  min_temperature_c: number;
  max_temperature_c: number;
  precipitation_mm: number;
  precipitation_probability_percent: number | null;
  max_wind_speed_kmh: number;
  weather_code: number;
}

export interface WeatherRead {
  latitude: number;
  longitude: number;
  timezone: string;
  provider: string;
  attribution: string;
  fetched_at: string;
  is_stale: boolean;
  current: {
    temperature_c: number;
    feels_like_c: number;
    relative_humidity_percent: number;
    precipitation_mm: number;
    weather_code: number;
    wind_speed_kmh: number;
    observed_at: string;
  };
  forecast: WeatherDay[];
  advisories?: { date: string; code: string; message: string; basis: string }[];
}
