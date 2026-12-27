import React, { useState } from 'react';

export interface Coordinates {
  latitude: string;
  longitude: string;
}

/** Manual coordinates with an optional one-time device position. */
export function LocationFields({ value, onChange }: { value: Coordinates; onChange: (value: Coordinates) => void }): React.ReactElement {
  const [message, setMessage] = useState('');

  const useDevice = () => {
    if (!navigator.geolocation) {
      setMessage('This device cannot share a location. Enter coordinates instead.');
      return;
    }
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setMessage('');
        onChange({ latitude: position.coords.latitude.toFixed(2), longitude: position.coords.longitude.toFixed(2) });
      },
      () => setMessage('Location permission was not given. Enter coordinates instead.'),
      { timeout: 10_000 },
    );
  };

  return (
    <>
      <label>Latitude<input type="number" min="-90" max="90" step="any" value={value.latitude} onChange={(event) => onChange({ ...value, latitude: event.target.value })} /></label>
      <label>Longitude<input type="number" min="-180" max="180" step="any" value={value.longitude} onChange={(event) => onChange({ ...value, longitude: event.target.value })} /></label>
      <button type="button" className="secondary-button" onClick={useDevice}>Use my location</button>
      {message && <p className="meta-text" role="status">{message}</p>}
    </>
  );
}
