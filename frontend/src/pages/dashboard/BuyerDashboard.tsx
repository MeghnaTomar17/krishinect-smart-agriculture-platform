import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Card } from '../../components/common/Card';
import { authService, type BuyerProfile } from '../../services/authService';
import { analyticsService } from '../../services/analyticsService';
import { cropService } from '../../services/cropService';
import { mandiService } from '../../services/mandiService';
import { messageService } from '../../services/messageService';
import { notificationService } from '../../services/notificationService';
import type { BuyerAnalytics } from '../../types/analytics';
import type { CropListing } from '../../types/marketplace';
import type { MandiPrice } from '../../types/mandi';
import type { ConversationSummary } from '../../types/message';
import type { Notification } from '../../types/notification';

function money(value: string): string {
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(Number(value));
}

export default function BuyerDashboard(): React.ReactElement {
  const [profile, setProfile] = useState<BuyerProfile | null>(null);
  const [listings, setListings] = useState<CropListing[] | null>(null);
  const [listingTotal, setListingTotal] = useState<number | null>(null);
  const [prices, setPrices] = useState<MandiPrice[] | null>(null);
  const [threads, setThreads] = useState<ConversationSummary[] | null>(null);
  const [notifications, setNotifications] = useState<Notification[] | null>(null);
  const [unreadNotificationCount, setUnreadNotificationCount] = useState<number | null>(null);
  const [activity, setActivity] = useState<BuyerAnalytics | null>(null);
  const [loading, setLoading] = useState(true);
  const [profileUnavailable, setProfileUnavailable] = useState(false);
  const [unavailableSections, setUnavailableSections] = useState<string[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    setProfileUnavailable(false);
    setUnavailableSections([]);
    setProfile(null); setListings(null); setListingTotal(null); setActivity(null); setPrices(null); setThreads(null); setNotifications(null); setUnreadNotificationCount(null);
    try {
      const buyer = await authService.getBuyerProfile();
      setProfile(buyer);
      const results = await Promise.allSettled([
        cropService.browseListings({ page: 1, page_size: 5, sort_by: 'created_at', sort_order: 'desc' }),
        mandiService.getPrices({ page: 1, page_size: 4 }),
        messageService.getThreads(),
        notificationService.list(),
        notificationService.getUnreadCount(),
        analyticsService.getBuyer(),
      ]);
      const labels = ['marketplace listings', 'mandi records', 'conversations', 'notifications', 'notification unread count', 'inquiry summary'];
      setUnavailableSections(results.flatMap((result, index) => result.status === 'rejected' ? [labels[index]] : []));
      if (results[0].status === 'fulfilled') {
        setListings(results[0].value.items);
        setListingTotal(results[0].value.total);
      }
      if (results[1].status === 'fulfilled') setPrices(results[1].value.items);
      if (results[2].status === 'fulfilled') setThreads(results[2].value);
      if (results[3].status === 'fulfilled') setNotifications(results[3].value);
      if (results[4].status === 'fulfilled') setUnreadNotificationCount(results[4].value);
      if (results[5].status === 'fulfilled') setActivity(results[5].value);
    } catch {
      setProfileUnavailable(true);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  const unreadMessages = threads?.reduce((total, thread) => total + thread.unread_count, 0) ?? 0;

  return <div className="page dashboard-page terrain-buyer" aria-busy={loading}>
    <header className="dashboard-hero dashboard-hero--buyer">
      <div><p className="eyebrow">BUYER WORKSPACE</p><h1>{profile ? `Welcome, ${profile.display_name}` : 'Find the right harvest'}</h1><p>{profile?.organization || 'Explore available crops, compare market context, and stay close to farmer conversations.'}</p></div>
      <div className="dashboard-hero-actions"><button type="button" className="ui-button ui-button--secondary" onClick={() => void load()} disabled={loading}>{loading ? 'Refreshing…' : 'Refresh overview'}</button><Link className="ui-button ui-button--primary" to="/marketplace">Browse marketplace <span aria-hidden="true">↗</span></Link></div>
    </header>

    {profileUnavailable && <div className="dashboard-alert" role="alert">We couldn’t load your buyer profile. <button type="button" onClick={() => void load()}>Retry</button></div>}
    {unavailableSections.length > 0 && <div className="dashboard-alert" role="status">Some overview data could not be loaded: {unavailableSections.join(', ')}. Use Refresh overview to try again.</div>}

    <div className="dashboard-metrics dashboard-metrics--buyer" aria-label="Workspace overview">
      <Card className="dashboard-metric dashboard-metric--highlight"><span>Active marketplace listings</span><strong>{listingTotal === null ? (loading ? '…' : '—') : listingTotal}</strong><small>All currently published listings</small></Card>
      <Card className="dashboard-metric"><span>Unread messages</span><strong>{threads ? unreadMessages : (loading ? '…' : '—')}</strong><small>{threads ? `${threads.length} conversation${threads.length === 1 ? '' : 's'}` : 'Conversation activity'}</small></Card>
      <Card className="dashboard-metric"><span>Unread updates</span><strong>{unreadNotificationCount ?? (loading ? '…' : '—')}</strong><small>All unread in-app notifications</small></Card>
      <Card className="dashboard-metric"><span>Open inquiries</span><strong>{activity ? (activity.inquiries_by_status.pending ?? 0) + (activity.inquiries_by_status.responded ?? 0) : (loading ? '…' : '—')}</strong><small>{activity ? <Link to="/inquiries">{activity.favorite_count} saved listing{activity.favorite_count === 1 ? '' : 's'}</Link> : 'Inquiry activity'}</small></Card>
    </div>

    <div className="dashboard-content-grid">
      <Card className="dashboard-panel dashboard-panel--wide">
        <div className="dashboard-panel-heading"><div><p className="eyebrow">MARKETPLACE</p><h2>Recently listed crops</h2></div><Link to="/marketplace">All listings <span aria-hidden="true">→</span></Link></div>
        {listings === null ? <p className="dashboard-muted">{loading ? 'Loading marketplace listings…' : 'Marketplace data is unavailable right now.'}</p> : listings.length === 0 ? <div className="dashboard-empty"><h3>No listings to show</h3><p>New farmer listings will appear here when they are published.</p><Link to="/marketplace">Open marketplace</Link></div> : <div className="dashboard-listings">{listings.map((listing) => <Link className="dashboard-listing-row" key={listing.id} to={`/marketplace/${listing.id}`}><span className="dashboard-listing-mark" aria-hidden="true">{listing.title.slice(0, 1).toUpperCase()}</span><span className="dashboard-listing-copy"><strong>{listing.title}</strong><small>{listing.farmer?.display_name ?? 'Farmer'}{listing.farmer?.district ? ` · ${listing.farmer.district}` : ''}</small></span><span className="dashboard-listing-price">{money(listing.price_per_unit)}<small>/ {listing.unit}</small></span></Link>)}</div>}
      </Card>

      <Card className="dashboard-panel">
        <div className="dashboard-panel-heading"><div><p className="eyebrow">CONVERSATIONS</p><h2>Recent messages</h2></div><Link to="/messages">Open inbox <span aria-hidden="true">→</span></Link></div>
        {threads === null ? <p className="dashboard-muted">{loading ? 'Loading conversations…' : 'Conversation data is unavailable right now.'}</p> : threads.length === 0 ? <div className="dashboard-empty"><p>No conversations yet.</p><Link to="/marketplace">Contact a farmer from a listing</Link></div> : <ul className="dashboard-simple-list">{threads.slice(0, 4).map((thread) => <li key={thread.other_user_id}><span className="dashboard-listing-mark dashboard-listing-mark--message" aria-hidden="true">{thread.other_user_name.slice(0, 1).toUpperCase()}</span><span className="dashboard-thread-copy"><strong>{thread.other_user_name}</strong><small>{thread.last_message}</small></span>{thread.unread_count > 0 && <span className="dashboard-count" aria-label={`${thread.unread_count} unread messages`}>{thread.unread_count}</span>}<Link aria-label={`Open conversation with ${thread.other_user_name}`} to={`/messages?with=${encodeURIComponent(thread.other_user_id)}`}>→</Link></li>)}</ul>}
      </Card>

      <Card className="dashboard-panel">
        <div className="dashboard-panel-heading"><div><p className="eyebrow">MARKET WATCH</p><h2>Latest mandi records</h2></div><Link to="/mandi">Explore prices <span aria-hidden="true">→</span></Link></div>
        {prices === null ? <p className="dashboard-muted">{loading ? 'Loading available market data…' : 'Market data is unavailable right now.'}</p> : prices.length === 0 ? <p className="dashboard-muted">No mandi records are available currently.</p> : <ul className="dashboard-price-list">{prices.map((price) => <li key={price.id}><span><strong>{price.crop?.name ?? 'Crop'}</strong><small>{[price.state, price.district, price.price_date].filter(Boolean).join(' · ')}</small></span><strong>{money(price.price_modal)}{price.unit && <small> / {price.unit}</small>}</strong></li>)}</ul>}
        <p className="dashboard-footnote">Dated records, not a forecast. See Mandi prices for the source and its freshness.</p>
      </Card>

      <Card className="dashboard-panel">
        <div className="dashboard-panel-heading"><div><p className="eyebrow">RECENT ACTIVITY</p><h2>Notifications</h2></div><Link to="/notifications">View all <span aria-hidden="true">→</span></Link></div>
        {notifications === null ? <p className="dashboard-muted">{loading ? 'Loading updates…' : 'Notifications are unavailable right now.'}</p> : notifications.length === 0 ? <p className="dashboard-muted">You’re all caught up. New conversation updates will appear here.</p> : <ul className="dashboard-notifications">{notifications.slice(0, 3).map((item) => { const sender = item.payload.message_available === true && typeof item.payload.sender_id === 'string' ? item.payload.sender_id : null; const messageId = typeof item.payload.message_id === 'string' ? item.payload.message_id : null; return <li key={item.id}><span className={`dashboard-unread-dot${item.is_read ? ' is-read' : ''}`} aria-label={item.is_read ? 'Read' : 'Unread'} /><span><strong>{item.type === 'message.received' ? 'New message' : 'Account update'}</strong><small>{new Date(item.created_at).toLocaleString()}</small></span>{sender && messageId && <Link aria-label="Open related conversation" to={`/messages?with=${encodeURIComponent(sender)}&message=${encodeURIComponent(messageId)}`}>→</Link>}</li>; })}</ul>}
      </Card>
    </div>
  </div>;
}
