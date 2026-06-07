/**
 * KrishiNect - components/marketplace/ListingCard.tsx
 *
 * Purpose: Reusable ListingCard component
 * Responsibilities: UI primitive shell
 * Future Dependencies: pages
 * TODO: Style and props in Phase 1
 */


import React from 'react';

export function ListingCard(props: React.PropsWithChildren): React.ReactElement {
  return <div className="krishinect-listingcard">{props.children}</div>;
}
