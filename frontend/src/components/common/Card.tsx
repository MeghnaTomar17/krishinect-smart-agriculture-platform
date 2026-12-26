import React from 'react';

export interface CardProps extends React.HTMLAttributes<HTMLElement> {
  as?: 'article' | 'section' | 'div';
  elevated?: boolean;
}

export function Card({ as = 'section', children, className = '', elevated = false, ...props }: CardProps): React.ReactElement {
  const Component = as;
  const classes = ['ui-card', elevated ? 'ui-card--elevated' : '', className].filter(Boolean).join(' ');
  return <Component {...props} className={classes}>{children}</Component>;
}
