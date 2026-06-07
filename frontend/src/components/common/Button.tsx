/**
 * KrishiNect - components/common/Button.tsx
 *
 * Purpose: Reusable Button component
 * Responsibilities: UI primitive shell
 * Future Dependencies: pages
 * TODO: Style and props in Phase 1
 */


import React from 'react';

export function Button(props: React.PropsWithChildren): React.ReactElement {
  return <div className="krishinect-button">{props.children}</div>;
}
