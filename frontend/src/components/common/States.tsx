import React from 'react';
import BrandLogo from './BrandLogo';

export function RouteLoading({ what }: { what?: string } = {}): React.ReactElement {
  return <div className="brand-route-state"><BrandLogo size="sm"/>{what ? <Loading what={what}/> : <p role="status">Loading...</p>}</div>;
}

export function Loading({ what }: { what: string }): React.ReactElement {
  return <p className="page-loading" role="status">Loading {what}…</p>;
}

export function ErrorNotice({ message, onRetry }: { message: string; onRetry?: () => void }): React.ReactElement {
  return (
    <div className="form-error" role="alert">
      {message}{' '}
      {onRetry && <button type="button" className="text-button" onClick={onRetry}>Try again</button>}
    </div>
  );
}

export function EmptyState({ title, children }: { title: string; children?: React.ReactNode }): React.ReactElement {
  return (
    <div className="empty-panel">
      <h3>{title}</h3>
      {children}
    </div>
  );
}

export function Pager({ page, pages, onPage, label }: { page: number; pages: number; onPage: (page: number) => void; label: string }): React.ReactElement | null {
  if (pages <= 1) return null;
  return (
    <nav className="pagination" aria-label={label}>
      <button type="button" disabled={page <= 1} onClick={() => onPage(page - 1)}>Previous</button>
      <span>Page {page} of {pages}</span>
      <button type="button" disabled={page >= pages} onClick={() => onPage(page + 1)}>Next</button>
    </nav>
  );
}
