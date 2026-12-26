import React from 'react';

export interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'quiet' | 'danger';
  isLoading?: boolean;
}

export function Button({
  children,
  className = '',
  disabled = false,
  isLoading = false,
  variant = 'primary',
  type = 'button',
  ...props
}: ButtonProps): React.ReactElement {
  const classes = ['ui-button', `ui-button--${variant}`, className].filter(Boolean).join(' ');
  return (
    <button {...props} className={classes} type={type} disabled={disabled || isLoading} aria-busy={isLoading || undefined}>
      {isLoading && <span className="ui-button__spinner" aria-hidden="true" />}
      {children}
    </button>
  );
}
