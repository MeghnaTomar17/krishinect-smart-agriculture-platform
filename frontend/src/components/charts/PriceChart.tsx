/**
 * KrishiNect - components/charts/PriceChart.tsx
 *
 * Purpose: Reusable PriceChart component
 * Responsibilities: UI primitive shell
 * Future Dependencies: pages
 * TODO: Style and props in Phase 1
 */


import React from 'react';

export function PriceChart(props: React.PropsWithChildren): React.ReactElement {
  return <div className="krishinect-pricechart">{props.children}</div>;
}
