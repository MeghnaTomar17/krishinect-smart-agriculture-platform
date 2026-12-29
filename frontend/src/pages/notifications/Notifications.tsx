import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../../components/common/Button';
import { Card } from '../../components/common/Card';
import { getErrorMessage } from '../../services/api';
import { notificationService } from '../../services/notificationService';
import type { Notification } from '../../types/notification';

export default function Notifications(): React.ReactElement {
  const [items, setItems] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadFailed, setLoadFailed] = useState(false);
  const [error, setError] = useState('');
  const [updating, setUpdating] = useState<string | null>(null);
  const [offset, setOffset] = useState(0);
  const [hasMore, setHasMore] = useState(false);
  const [markingAll, setMarkingAll] = useState(false);
  const load = useCallback(async (requestedOffset: number) => {
    setLoading(true);
    setLoadFailed(false);
    setError('');
    try {
      const page = await notificationService.listPage(requestedOffset);
      setItems(page.items);
      setHasMore(page.hasMore);
      setOffset(requestedOffset);
    }
    catch (err) { setLoadFailed(true); setError(getErrorMessage(err)); }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { void load(0); }, [load]);

  const markRead = async (item: Notification) => {
    setUpdating(item.id);
    try {
      const updated = await notificationService.markRead(item.id);
      setItems((current) => current.map((entry) => entry.id === updated.id ? updated : entry));
      window.dispatchEvent(new Event('krishinect:notifications-changed'));
    } catch (err) { setError(getErrorMessage(err)); }
    finally { setUpdating(null); }
  };

  const markAllRead = async () => {
    setMarkingAll(true);
    setError('');
    try {
      await notificationService.markAllRead();
      setItems((current) => current.map((entry) => ({ ...entry, is_read: true })));
      window.dispatchEvent(new Event('krishinect:notifications-changed'));
    } catch (err) { setError(getErrorMessage(err)); }
    finally { setMarkingAll(false); }
  };

  return <section className="page-stack">
    <header className="page-heading"><div><p className="eyebrow">YOUR ACTIVITY</p><h1>Notifications</h1><p>Updates about conversations and activity on your account.</p></div>{!loadFailed && items.some((item) => !item.is_read) && <Button type="button" variant="secondary" disabled={markingAll || loading} onClick={() => void markAllRead()}>{markingAll ? 'Marking all read…' : 'Mark all as read'}</Button>}</header>
    {error && <div className="form-alert" role="alert">{error} <button type="button" onClick={() => void load(offset)}>Try again</button></div>}
    {loading ? <Card><p role="status">Loading notifications…</p></Card>
      : loadFailed ? null : items.length === 0 ? <Card><div className="empty-state"><h2>You’re all caught up</h2><p>New conversation updates will appear here.</p></div></Card>
        : <><div className="notification-list">{items.map((item) => {
          const sender = item.payload.message_available === true && typeof item.payload.sender_id === 'string'
            ? item.payload.sender_id
            : null;
          const messageId = typeof item.payload.message_id === 'string' ? item.payload.message_id : null;
          return <Card key={item.id}><article className={`notification-row${item.is_read ? '' : ' is-unread'}`}>
            <div><span className="eyebrow">{item.type === 'message.received' ? 'NEW MESSAGE' : 'ACCOUNT UPDATE'}</span><p>{item.type === 'message.received' ? 'You received a new message.' : 'There is an update to your account.'}</p><time dateTime={item.created_at}>{new Date(item.created_at).toLocaleString()}</time></div>
            <div className="notification-actions">{sender && messageId && <Link className="ui-button ui-button--secondary" to={`/messages?with=${encodeURIComponent(sender)}&message=${encodeURIComponent(messageId)}`}>Open message</Link>}{!item.is_read && <Button type="button" variant="secondary" disabled={updating === item.id} onClick={() => void markRead(item)}>{updating === item.id ? 'Saving…' : 'Mark read'}</Button>}</div>
          </article></Card>;
        })}</div><nav className="pagination" aria-label="Notification pages"><button type="button" disabled={loading || offset === 0} onClick={() => void load(Math.max(0, offset - 20))}>Previous</button><span aria-live="polite">Showing {offset + 1}–{offset + items.length}</span><button type="button" disabled={loading || !hasMore} onClick={() => void load(offset + 20)}>Next</button></nav></>}
  </section>;
}
