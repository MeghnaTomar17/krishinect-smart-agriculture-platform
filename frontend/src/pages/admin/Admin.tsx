import React, { useCallback, useEffect, useState } from 'react';
import { EmptyState, ErrorNotice, Loading, Pager } from '../../components/common/States';
import { getErrorMessage } from '../../services/api';
import { adminService } from '../../services/adminService';
import type { PaginatedResponse } from '../../types/marketplace';
import type { AdminListing, AdminOverview, AdminUser, AuditEvent, Report } from '../../types/platform';
import { formatDateTime, label } from '../../utils/format';
import KnowledgeManagement from './KnowledgeManagement';
import MarketDataManagement from './MarketDataManagement';

type Tab = 'overview' | 'reports' | 'users' | 'listings' | 'knowledge' | 'market_data' | 'audit';
const TABS: Tab[] = ['overview', 'reports', 'users', 'listings', 'knowledge', 'market_data', 'audit'];

/** Every admin change needs a reason, which is written to the audit trail. */
function askReason(action: string): string | null {
  const reason = window.prompt(`Reason to ${action} (recorded in the audit trail)`)?.trim();
  return reason && reason.length >= 3 ? reason : null;
}

function counts(values: Record<string, number>): string {
  return Object.entries(values).map(([key, value]) => `${label(key)}: ${value}`).join(' · ') || 'None';
}

function Overview(): React.ReactElement {
  const [data, setData] = useState<AdminOverview | null>(null);
  const [error, setError] = useState('');
  const load = useCallback(() => {
    setError('');
    adminService.overview().then(setData).catch((err) => setError(getErrorMessage(err)));
  }, []);
  useEffect(load, [load]);
  if (error) return <ErrorNotice message={error} onRetry={load} />;
  if (!data) return <Loading what="overview" />;
  return (
    <section className="panel" aria-label="Operational counts">
      <dl className="conditions-list">
        <dt>Accounts by role</dt><dd>{counts(data.users_by_role)}</dd>
        <dt>Suspended accounts</dt><dd>{data.suspended_users}</dd>
        <dt>Listings by status</dt><dd>{counts(data.listings_by_status)}</dd>
        <dt>Hidden listings</dt><dd>{data.hidden_listings}</dd>
        <dt>Open reports</dt><dd>{data.open_reports}</dd>
        <dt>Market price rows</dt><dd>{data.market_data_rows}</dd>
        <dt>Weather provider</dt><dd>{data.weather_provider}</dd>
        <dt>Market sources</dt>
        <dd>
          {data.market_sources.length === 0 ? 'No imports recorded' : data.market_sources.map((source) =>
            `${source.source}: ${source.latest_observation ?? 'no observations'}${source.is_stale ? ' (stale)' : ''}, ${source.rejected_count} rejected rows`).join('; ')}
        </dd>
      </dl>
    </section>
  );
}

interface ListProps<T extends { id: string }> {
  load: (page: number, search: string) => Promise<PaginatedResponse<T>>;
  empty: string;
  searchable?: boolean;
  render: (item: T, act: (action: () => Promise<void>) => void) => React.ReactNode;
}

function AdminList<T extends { id: string }>({ load, empty, searchable, render }: ListProps<T>): React.ReactElement {
  const [data, setData] = useState<PaginatedResponse<T> | null>(null);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [error, setError] = useState('');

  const refresh = useCallback(async () => {
    try {
      setData(await load(page, search));
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }, [load, page, search]);

  useEffect(() => { setError(''); void refresh(); }, [refresh]);

  const act = (action: () => Promise<void>) => {
    setError('');
    action().then(refresh).catch((err) => setError(getErrorMessage(err)));
  };

  return (
    <section className="panel">
      {searchable && (
        <div className="toolbar aligned-filter-toolbar">
          <div className="filter-field">
            <label htmlFor="admin-search">Search</label>
            <input id="admin-search" type="search" value={search} maxLength={255} onChange={(event) => { setPage(1); setSearch(event.target.value); }} />
          </div>
        </div>
      )}
      {error && <ErrorNotice message={error} />}
      {!data ? (error ? null : <Loading what="records" />) : data.items.length === 0 ? <EmptyState title={empty} /> : (
        <ul className="record-list">{data.items.map((item) => <li key={item.id}>{render(item, act)}</li>)}</ul>
      )}
      {data && <Pager page={data.page} pages={data.pages} onPage={setPage} label="Admin pages" />}
    </section>
  );
}

const loadReports = (page: number) => adminService.reports(page);
const loadUsers = (page: number, search: string) => adminService.users(search, page);
const loadListings = (page: number, search: string) => adminService.listings(search, page);
const loadAudit = (page: number) => adminService.audit(page);

export default function Admin(): React.ReactElement {
  const [tab, setTab] = useState<Tab>('overview');
  return (
    <section className="page platform-page">
      <header className="page-header"><div><p className="eyebrow">Administration</p><h1>Platform moderation</h1></div></header>
      <nav className="toolbar" aria-label="Administration sections">
        {TABS.map((item) => (
          <button key={item} type="button" className={item === tab ? undefined : 'secondary-button'} aria-current={item === tab ? 'page' : undefined} onClick={() => setTab(item)}>
            {label(item)}
          </button>
        ))}
      </nav>
      {tab === 'overview' && <Overview />}
      {tab === 'knowledge' && <KnowledgeManagement />}
      {tab === 'market_data' && <MarketDataManagement />}
      {tab === 'reports' && (
        <AdminList<Report> key="reports" load={loadReports} empty="No open reports" render={(report, act) => {
          const resolve = (status: 'resolved' | 'dismissed') => {
            const note = askReason(status === 'resolved' ? 'resolve this report' : 'dismiss this report');
            if (note) act(() => adminService.resolveReport(report.id, status, note));
          };
          return (
            <>
              <div><strong>{report.listing_title}</strong><span>{report.reason}</span><span className="meta-text">{formatDateTime(report.created_at)}</span></div>
              <div className="row-actions">
                <button type="button" onClick={() => resolve('resolved')}>Resolve</button>
                <button type="button" className="secondary-button" onClick={() => resolve('dismissed')}>Dismiss</button>
              </div>
            </>
          );
        }} />
      )}
      {tab === 'users' && (
        <AdminList<AdminUser> key="users" searchable load={loadUsers} empty="No matching accounts" render={(account, act) => (
          <>
            <div><strong>{account.email}</strong><span className="meta-text">{label(account.role)} · {account.is_active ? 'Active' : 'Suspended'}</span></div>
            {account.role !== 'admin' && (
              <button type="button" className="secondary-button" onClick={() => {
                const reason = askReason(account.is_active ? 'suspend this account' : 'reactivate this account');
                if (reason) act(() => adminService.setUserActive(account.id, !account.is_active, reason));
              }}>{account.is_active ? 'Suspend' : 'Reactivate'}</button>
            )}
          </>
        )} />
      )}
      {tab === 'listings' && (
        <AdminList<AdminListing> key="listings" searchable load={loadListings} empty="No matching listings" render={(listing, act) => (
          <>
            <div>
              <strong>{listing.title}</strong>
              <span className="meta-text">{listing.farmer_name} · {label(listing.status)}{listing.hidden_at ? ` · hidden: ${listing.hidden_reason}` : ''}</span>
            </div>
            <button type="button" className="secondary-button" onClick={() => {
              const reason = askReason(listing.hidden_at ? 'restore this listing' : 'hide this listing');
              if (reason) act(() => adminService.setListingHidden(listing.id, !listing.hidden_at, reason));
            }}>{listing.hidden_at ? 'Restore' : 'Hide'}</button>
          </>
        )} />
      )}
      {tab === 'audit' && (
        <AdminList<AuditEvent> key="audit" load={loadAudit} empty="No administrative actions yet" render={(event) => (
          <div><strong>{label(event.action)}</strong><span>{event.reason}</span><span className="meta-text">{formatDateTime(event.created_at)}</span></div>
        )} />
      )}
    </section>
  );
}
