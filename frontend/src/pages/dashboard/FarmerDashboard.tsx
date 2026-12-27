import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Card } from '../../components/common/Card';
import { authService, type FarmerProfile } from '../../services/authService';
import { cropService } from '../../services/cropService';
import { analyticsService } from '../../services/analyticsService';
import { fieldService } from '../../services/fieldService';
import { inquiryService } from '../../services/inquiryService';
import { mandiService } from '../../services/mandiService';
import { messageService } from '../../services/messageService';
import { notificationService } from '../../services/notificationService';
import type { CropListing, ListingAnalytics } from '../../types/marketplace';
import { PredictionList } from '../../components/fields/PredictionList';
import type { Field, PredictionRecord } from '../../types/field';
import type { MandiPrice } from '../../types/mandi';
import type { ConversationSummary } from '../../types/message';
import type { Notification } from '../../types/notification';
import { formatArea, today } from '../../utils/format';

function money(value: string | null | undefined): string {
  if (!value) return '—';
  return new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 0 }).format(Number(value));
}

export default function FarmerDashboard(): React.ReactElement {
  const [profile, setProfile] = useState<FarmerProfile | null>(null);
  const [analytics, setAnalytics] = useState<ListingAnalytics | null>(null);
  const [listings, setListings] = useState<CropListing[] | null>(null);
  const [fields, setFields] = useState<{ items: Field[]; total: number } | null>(null);
  const [land, setLand] = useState<{ hectares: number; activeCycles: number } | null>(null);
  const [openInquiries, setOpenInquiries] = useState<number | null>(null);
  const [advice, setAdvice] = useState<PredictionRecord[] | null>(null);
  const [prices, setPrices] = useState<MandiPrice[] | null>(null);
  const [threads, setThreads] = useState<ConversationSummary[] | null>(null);
  const [notifications, setNotifications] = useState<Notification[] | null>(null);
  const [unreadNotificationCount, setUnreadNotificationCount] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [profileUnavailable, setProfileUnavailable] = useState(false);
  const [unavailableSections, setUnavailableSections] = useState<string[]>([]);

  const load = useCallback(async () => {
    setLoading(true);
    setProfileUnavailable(false);
    setUnavailableSections([]);
    setProfile(null); setAnalytics(null); setListings(null); setFields(null); setLand(null); setOpenInquiries(null); setAdvice(null); setPrices(null); setThreads(null); setNotifications(null); setUnreadNotificationCount(null);
    try {
      const farmer = await authService.getFarmerProfile();
      setProfile(farmer);
      const results = await Promise.allSettled([
        cropService.getAnalytics(),
        cropService.getMyListings({ page: 1, page_size: 4, sort_by: 'created_at', sort_order: 'desc' }),
        fieldService.listFields({ page_size: 4 }),
        mandiService.getPrices({ state: farmer.state ?? undefined, page: 1, page_size: 4 }),
        messageService.getThreads(),
        notificationService.list(),
        notificationService.getUnreadCount(),
        analyticsService.getFarmer(today(), today()),
        inquiryService.list({ status: 'pending' }),
        fieldService.listPredictions({ page_size: 3 }),
      ]);
      const labels = ['listing metrics', 'your listings', 'fields', 'mandi records', 'conversations', 'notifications', 'notification unread count', 'field summary', 'inquiries', 'saved advice'];
      setUnavailableSections(results.flatMap((result, index) => result.status === 'rejected' ? [labels[index]] : []));
      if (results[0].status === 'fulfilled') setAnalytics(results[0].value);
      if (results[1].status === 'fulfilled') setListings(results[1].value.items);
      if (results[2].status === 'fulfilled') setFields(results[2].value);
      if (results[7].status === 'fulfilled') {
        setLand({ hectares: results[7].value.farm_area_hectares, activeCycles: results[7].value.crop_cycles_by_status?.active ?? 0 });
      }
      if (results[8].status === 'fulfilled') setOpenInquiries(results[8].value.total);
      if (results[9].status === 'fulfilled') setAdvice(results[9].value.items);
      if (results[3].status === 'fulfilled') setPrices(results[3].value.items);
      if (results[4].status === 'fulfilled') setThreads(results[4].value);
      if (results[5].status === 'fulfilled') setNotifications(results[5].value);
      if (results[6].status === 'fulfilled') setUnreadNotificationCount(results[6].value);
    } catch {
      setProfileUnavailable(true);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  const unreadMessages = threads?.reduce((total, thread) => total + thread.unread_count, 0) ?? 0;

  return <div className="page dashboard-page" aria-busy={loading}>
    <header className="dashboard-hero dashboard-hero--farmer">
      <div><p className="eyebrow">FARMER WORKSPACE</p><h1>{profile ? `Good day, ${profile.display_name}` : 'Your farm at a glance'}</h1><p>{profile?.district && profile?.state ? `${profile.district}, ${profile.state}` : 'Your listings, market context, and farm activity in one place.'}</p></div>
      <div className="dashboard-hero-actions"><button type="button" className="ui-button ui-button--secondary" onClick={() => void load()} disabled={loading}>{loading ? 'Refreshing…' : 'Refresh overview'}</button><Link className="ui-button ui-button--primary" to="/marketplace/create">Create a listing <span aria-hidden="true">↗</span></Link></div>
    </header>

    {profileUnavailable && <div className="dashboard-alert" role="alert">We couldn’t load your farmer profile. <button type="button" onClick={() => void load()}>Retry</button></div>}
    {unavailableSections.length > 0 && <div className="dashboard-alert" role="status">Some overview data could not be loaded: {unavailableSections.join(', ')}. Use Refresh overview to try again.</div>}

    <div className="dashboard-metrics" aria-label="Field overview">
      <Card className="dashboard-metric dashboard-metric--highlight"><span>Fields</span><strong>{fields?.total ?? (loading ? '…' : '—')}</strong><small>Active fields you have saved</small></Card>
      <Card className="dashboard-metric"><span>Mapped area</span><strong>{land ? `${land.hectares.toLocaleString('en-IN', { maximumFractionDigits: 2 })} ha` : (loading ? '…' : '—')}</strong><small>Across active fields</small></Card>
      <Card className="dashboard-metric"><span>Crops growing</span><strong>{land?.activeCycles ?? (loading ? '…' : '—')}</strong><small>Active crop cycles</small></Card>
      <Card className="dashboard-metric"><span>Open buyer inquiries</span><strong>{openInquiries ?? (loading ? '…' : '—')}</strong><small><Link to="/inquiries">Waiting for your reply</Link></small></Card>
    </div>

    <div className="dashboard-metrics" aria-label="Listing overview">
      <Card className="dashboard-metric dashboard-metric--highlight"><span>Active listings</span><strong>{analytics?.active_listings ?? (loading ? '…' : '—')}</strong><small>Currently visible to buyers</small></Card>
      <Card className="dashboard-metric"><span>All listings</span><strong>{analytics?.total_listings ?? (loading ? '…' : '—')}</strong><small>Across your account</small></Card>
      <Card className="dashboard-metric"><span>Unread messages</span><strong>{threads ? unreadMessages : (loading ? '…' : '—')}</strong><small>{threads ? `${threads.length} conversation${threads.length === 1 ? '' : 's'}` : 'Conversation activity'}</small></Card>
      <Card className="dashboard-metric"><span>Unread updates</span><strong>{unreadNotificationCount ?? (loading ? '…' : '—')}</strong><small>All unread in-app notifications</small></Card>
    </div>

    <div className="dashboard-content-grid">
      <Card className="dashboard-panel">
        <div className="dashboard-panel-heading"><div><p className="eyebrow">ADVICE</p><h2>Recent advice</h2></div><Link to="/weather">Check weather <span aria-hidden="true">→</span></Link></div>
        {advice === null ? <p className="dashboard-muted">{loading ? 'Loading saved advice…' : 'Saved advice is unavailable right now.'}</p> : <PredictionList items={advice} emptyText="No saved advice yet. Run crop or fertilizer advice and it will appear here." />}
      </Card>
      <Card className="dashboard-panel dashboard-panel--wide">
        <div className="dashboard-panel-heading"><div><p className="eyebrow">MARKETPLACE</p><h2>Recent listings</h2></div><Link to="/marketplace/mine">Manage listings <span aria-hidden="true">→</span></Link></div>
        {listings === null ? <p className="dashboard-muted">{loading ? 'Loading your listings…' : 'Listing activity is unavailable right now.'}</p> : listings.length === 0 ? <div className="dashboard-empty"><h3>Start with your first listing</h3><p>Share crop availability with buyers when you’re ready.</p><Link to="/marketplace/create">Create listing</Link></div> : <div className="dashboard-listings">{listings.map((listing) => <Link className="dashboard-listing-row" key={listing.id} to={`/marketplace/${listing.id}`}><span className="dashboard-listing-mark" aria-hidden="true">{listing.title.slice(0, 1).toUpperCase()}</span><span className="dashboard-listing-copy"><strong>{listing.title}</strong><small>{listing.quantity} {listing.unit} · {money(listing.price_per_unit)} / {listing.unit}</small></span><span className={`dashboard-status dashboard-status--${listing.status}`}>{listing.status}</span></Link>)}</div>}
      </Card>

      <Card className="dashboard-panel">
        <div className="dashboard-panel-heading"><div><p className="eyebrow">YOUR LAND</p><h2>Your fields</h2></div><Link to="/farms">All fields <span aria-hidden="true">→</span></Link></div>
        {fields === null ? <p className="dashboard-muted">{loading ? 'Loading your fields…' : 'Fields are unavailable right now.'}</p> : fields.items.length === 0 ? <div className="dashboard-empty"><p>No fields yet.</p><Link to="/maps">Draw your first field</Link></div> : <ul className="dashboard-simple-list">{fields.items.map((field) => <li key={field.id}><span className="dashboard-listing-mark dashboard-listing-mark--map" aria-hidden="true">⌖</span><span><strong><Link to={`/fields/${field.id}`}>{field.name}</Link></strong><small>{formatArea(field.area_sq_m, field.area_hectares)}</small></span></li>)}</ul>}
      </Card>

      <Card className="dashboard-panel">
        <div className="dashboard-panel-heading"><div><p className="eyebrow">MARKET WATCH</p><h2>{profile?.state ? `Prices in ${profile.state}` : 'Latest mandi prices'}</h2></div><Link to="/mandi">Explore <span aria-hidden="true">→</span></Link></div>
        {prices === null ? <p className="dashboard-muted">{loading ? 'Loading available market data…' : 'Market data is unavailable right now.'}</p> : prices.length === 0 ? <p className="dashboard-muted">No mandi records are available for this area yet.</p> : <ul className="dashboard-price-list">{prices.map((price) => <li key={price.id}><span><strong>{price.crop?.name ?? 'Crop'}</strong><small>{[price.mandi_name, price.district, price.price_date].filter(Boolean).join(' · ')}</small></span><strong>{money(price.price_modal)}</strong></li>)}</ul>}
        <p className="dashboard-footnote">Dated records, not live rates. See Mandi prices for the source and its freshness.</p>
      </Card>

      <Card className="dashboard-panel">
        <div className="dashboard-panel-heading"><div><p className="eyebrow">RECENT ACTIVITY</p><h2>Notifications</h2></div><Link to="/notifications">View all <span aria-hidden="true">→</span></Link></div>
        {notifications === null ? <p className="dashboard-muted">{loading ? 'Loading updates…' : 'Notifications are unavailable right now.'}</p> : notifications.length === 0 ? <p className="dashboard-muted">You’re all caught up. New conversation updates will appear here.</p> : <ul className="dashboard-notifications">{notifications.slice(0, 3).map((item) => { const sender = item.payload.message_available === true && typeof item.payload.sender_id === 'string' ? item.payload.sender_id : null; const messageId = typeof item.payload.message_id === 'string' ? item.payload.message_id : null; return <li key={item.id}><span className={`dashboard-unread-dot${item.is_read ? ' is-read' : ''}`} aria-label={item.is_read ? 'Read' : 'Unread'} /><span><strong>{item.type === 'message.received' ? 'New message' : 'Account update'}</strong><small>{new Date(item.created_at).toLocaleString()}</small></span>{sender && messageId && <Link aria-label="Open related conversation" to={`/messages?with=${encodeURIComponent(sender)}&message=${encodeURIComponent(messageId)}`}>→</Link>}</li>; })}</ul>}
      </Card>

      <Card className="dashboard-panel dashboard-panel--advice">
        <p className="eyebrow">PLAN WITH CONFIDENCE</p><h2>Advice for your next season</h2><p>Use the existing crop and fertilizer recommendation tools with your field conditions.</p><div className="dashboard-quick-links"><Link to="/crop-recommendation">Crop recommendation <span aria-hidden="true">→</span></Link><Link to="/fertilizer-recommendation">Fertilizer recommendation <span aria-hidden="true">→</span></Link><Link to="/messages">Open conversations <span aria-hidden="true">→</span></Link></div>
      </Card>
    </div>
  </div>;
}
