/**
 * KrishiNect - components/dashboard/StatCard.tsx
 *
 * Purpose: Reusable StatCard component
 * Responsibilities: UI primitive shell
 * Future Dependencies: pages
 * TODO: Style and props in Phase 1
 */


import React from 'react';

export function StatCard(props: React.PropsWithChildren): React.ReactElement {
  return <div className="krishinect-statcard">{props.children}</div>;
}
