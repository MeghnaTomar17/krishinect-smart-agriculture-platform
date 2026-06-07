/**
 * KrishiNect - components/maps/MapContainer.tsx
 *
 * Purpose: Reusable MapContainer component
 * Responsibilities: UI primitive shell
 * Future Dependencies: pages
 * TODO: Style and props in Phase 1
 */


import React from 'react';

export function MapContainer(props: React.PropsWithChildren): React.ReactElement {
  return <div className="krishinect-mapcontainer">{props.children}</div>;
}
