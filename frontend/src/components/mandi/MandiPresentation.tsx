import React from 'react';
import type { MandiSyncStatus } from '../../types/mandi';

/** Group INR values without rounding or coercing the source decimal string. */
export function formatMandiPrice(value: string): string {
  const match = /^(-?)(\d+)(\.\d+)?$/.exec(value);
  if (!match) return `₹${value}`;
  const [, sign, integer, fraction = ''] = match;
  const prefix = integer.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ',');
  return `₹${sign}${prefix ? `${prefix},` : ''}${integer.slice(-3)}${fraction}`;
}

/** Preserve attribution text and link only actual HTTP(S) source references. */
export function SourceAttribution({ value, fallback = 'Unverified source' }: { value?: string | null; fallback?: string }): React.ReactElement {
  if (!value) return <>{fallback}</>;
  return <>{value.split(/(https?:\/\/[^\s<>]+)/g).map((part, index) => {
    if (!/^https?:\/\//i.test(part)) return <React.Fragment key={index}>{part}</React.Fragment>;
    const address = part.replace(/[;,.)]+$/, '');
    try {
      const url = new URL(address);
      if (url.username || url.password || !['https:', 'http:'].includes(url.protocol)) return <React.Fragment key={index}>{part}</React.Fragment>;
      return <React.Fragment key={index}><a href={address} target="_blank" rel="noreferrer noopener" title={address}>{url.hostname.replace(/^www\./, '')}</a>{part.slice(address.length)}</React.Fragment>;
    } catch {
      return <React.Fragment key={index}>{part}</React.Fragment>;
    }
  })}</>;
}

export function marketTimestamp(value?: string | null): string {
  if (!value) return 'Not recorded';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? 'Not recorded' : new Intl.DateTimeFormat('en-IN', { dateStyle: 'medium', timeStyle: 'short', timeZone: 'Asia/Kolkata' }).format(date) + ' IST';
}

export function MandiSyncDetails({ status }: { status: MandiSyncStatus }): React.ReactElement {
  return <div className="mandi-sync-details">
    <dl className="mandi-status-facts">
      <div><dt>Selected provider</dt><dd>{status.provider === 'india_api' ? 'India API (AGMARKNET intermediary)' : 'Official AGMARKNET API'}</dd></div>
      <div><dt>API synchronization</dt><dd>{status.enabled ? status.status.replace(/_/g, ' ') : 'Disabled'}</dd></div>
      <div><dt>Configured schedule</dt><dd>{status.schedule === '20:00 Asia/Kolkata' ? 'Daily, 8 PM IST' : status.schedule || 'Not reported'}</dd></div>
      <div><dt>Last attempt</dt><dd>{marketTimestamp(status.last_attempt_at)}</dd></div>
      <div><dt>Last successful sync</dt><dd>{marketTimestamp(status.last_success_at)}</dd></div>
      {status.next_attempt_at && <div><dt>Attempt limit / cooldown until</dt><dd>{marketTimestamp(status.next_attempt_at)}</dd></div>}
    </dl>
    {!status.last_success_at && <p className="meta-text">No successful automatic synchronization has been recorded. Imported observations remain available.</p>}
    {status.failure_message && <p className="notice" role="status">{status.failure_message}. Previously imported observations are retained.</p>}
  </div>;
}
