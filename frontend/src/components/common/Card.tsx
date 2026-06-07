/**
 * KrishiNect - components/common/Card.tsx
 *
 * Purpose: Reusable Card component
 * Responsibilities: UI primitive shell
 * Future Dependencies: pages
 * TODO: Style and props in Phase 1
 */


import React from 'react';

export function Card(props: React.PropsWithChildren): React.ReactElement {
  return <div className="krishinect-card">{props.children}</div>;
}
