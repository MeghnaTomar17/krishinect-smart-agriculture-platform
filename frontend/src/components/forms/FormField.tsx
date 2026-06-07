/**
 * KrishiNect - components/forms/FormField.tsx
 *
 * Purpose: Reusable FormField component
 * Responsibilities: UI primitive shell
 * Future Dependencies: pages
 * TODO: Style and props in Phase 1
 */


import React from 'react';

export function FormField(props: React.PropsWithChildren): React.ReactElement {
  return <div className="krishinect-formfield">{props.children}</div>;
}
