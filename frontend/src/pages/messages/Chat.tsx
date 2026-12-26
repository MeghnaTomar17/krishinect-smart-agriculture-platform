import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { getErrorMessage } from '../../services/api';
import { cropService } from '../../services/cropService';
import { messageService } from '../../services/messageService';
import type { ConversationSummary, Message, MessageCursor } from '../../types/message';

export default function Chat(): React.ReactElement {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [threads, setThreads] = useState<ConversationSummary[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [olderCursor, setOlderCursor] = useState<MessageCursor | null>(null);
  const [hasOlderMessages, setHasOlderMessages] = useState(false);
  const [selectedUserId, setSelectedUserId] = useState<string | null>(searchParams.get('with'));
  const [listingId, setListingId] = useState<string | null>(searchParams.get('listing'));
  const [listingTitle, setListingTitle] = useState<string | null>(null);
  const [body, setBody] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [loadingOlder, setLoadingOlder] = useState(false);
  const [focusMessageMissing, setFocusMessageMissing] = useState(false);
  const messagesRef = useRef<HTMLDivElement>(null);

  const loadThreads = useCallback(async () => {
    const data = await messageService.getThreads();
    setThreads(data);
  }, []);

  const loadConversation = useCallback(async (otherUserId: string) => {
    const panel = messagesRef.current;
    const wasNearBottom = !panel || panel.scrollHeight - panel.scrollTop - panel.clientHeight < 80;
    const page = await messageService.getConversationPage(otherUserId);
    window.dispatchEvent(new Event('krishinect:messages-changed'));
    window.dispatchEvent(new Event('krishinect:notifications-changed'));
    setMessages(page.messages);
    setOlderCursor(page.nextCursor);
    setHasOlderMessages(page.hasMore);
    window.requestAnimationFrame(() => {
      const panel = messagesRef.current;
      if (panel && wasNearBottom) panel.scrollTop = panel.scrollHeight;
    });
    return page;
  }, []);

  useEffect(() => {
    if (!selectedUserId) return undefined;
    let inFlight = false;
    const poll = async () => {
      if (inFlight || document.visibilityState !== 'visible') return;
      inFlight = true;
      try {
        await Promise.all([loadConversation(selectedUserId), loadThreads()]);
      } catch (err) {
        setError(getErrorMessage(err));
      } finally {
        inFlight = false;
      }
    };
    const timer = window.setInterval(() => void poll(), 15_000);
    return () => window.clearInterval(timer);
  }, [loadConversation, loadThreads, selectedUserId]);

  const handleLoadOlder = async () => {
    if (!selectedUserId || !olderCursor || loadingOlder) return;
    setLoadingOlder(true);
    setError('');
    const previousHeight = messagesRef.current?.scrollHeight ?? 0;
    try {
      const page = await messageService.getConversationPage(selectedUserId, olderCursor);
      setMessages((current) => [...page.messages, ...current]);
      setOlderCursor(page.nextCursor);
      setHasOlderMessages(page.hasMore);
      window.requestAnimationFrame(() => {
        const panel = messagesRef.current;
        if (panel) panel.scrollTop += panel.scrollHeight - previousHeight;
      });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoadingOlder(false);
    }
  };

  useEffect(() => {
    const bootstrap = async () => {
      setLoading(true);
      setError('');
      try {
        await loadThreads();

        const withParam = searchParams.get('with');
        const listingParam = searchParams.get('listing');

        if (listingParam && !withParam) {
          const listing = await cropService.getListing(listingParam);
          const farmerUserId = listing.farmer?.user_id;
          if (farmerUserId) {
            setSelectedUserId(farmerUserId);
            setListingId(listingParam);
            setListingTitle(listing.title);
            setSearchParams({ with: farmerUserId, listing: listingParam }, { replace: true });
            await loadConversation(farmerUserId);
            return;
          }
        }

        if (withParam) {
          setSelectedUserId(withParam);
          if (listingParam) {
            setListingId(listingParam);
            const listing = await cropService.getListing(listingParam);
            setListingTitle(listing.title);
          }
          await loadConversation(withParam);
        }
      } catch (err) {
        setError(getErrorMessage(err));
      } finally {
        setLoading(false);
      }
    };
    void bootstrap();
  }, [loadConversation, loadThreads, searchParams, setSearchParams]);

  useEffect(() => {
    const messageId = searchParams.get('message');
    if (!messageId || messages.length === 0) return;
    const target = messagesRef.current?.querySelector<HTMLElement>(`[data-message-id="${CSS.escape(messageId)}"]`);
    if (target) {
      setFocusMessageMissing(false);
      target.scrollIntoView({ block: 'center', behavior: 'smooth' });
    } else if (!hasOlderMessages) {
      setFocusMessageMissing(true);
    }
  }, [hasOlderMessages, messages, searchParams]);

  const handleSelectThread = async (otherUserId: string) => {
    setSelectedUserId(otherUserId);
    setListingId(null);
    setListingTitle(null);
    setSearchParams({ with: otherUserId });
    try {
      await loadConversation(otherUserId);
      await loadThreads();
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  const handleSend = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!selectedUserId || !body.trim()) return;
    setSending(true);
    setError('');
    try {
      await messageService.sendMessage({
        body,
        recipient_id: selectedUserId,
        listing_id: listingId ?? undefined,
      });
      setBody('');
      await loadConversation(selectedUserId);
      await loadThreads();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSending(false);
    }
  };

  const activeThread = threads.find((thread) => thread.other_user_id === selectedUserId);

  return (
    <div className="page chat-page">
      <h1>Messages</h1>
      <p className="page-subtitle">Internal buyer ↔ farmer messaging</p>
      {error && <div className="form-error" role="alert">{error} <button type="button" onClick={() => {
        void (async () => {
          try {
            await loadThreads();
            if (selectedUserId) await loadConversation(selectedUserId);
            setError('');
          } catch (err) { setError(getErrorMessage(err)); }
        })();
      }}>Try again</button></div>}

      <div className="chat-layout">
        <aside className="chat-threads">
          <h2>Conversations</h2>
          {loading && threads.length === 0 ? (
            <p className="meta-text">Loading...</p>
          ) : threads.length === 0 ? (
            <p className="empty-state">No conversations yet.</p>
          ) : (
            threads.map((thread) => (
              <button
                key={thread.other_user_id}
                type="button"
                className={`thread-item ${selectedUserId === thread.other_user_id ? 'active' : ''}`}
                onClick={() => void handleSelectThread(thread.other_user_id)}
              >
                <strong>{thread.other_user_name}</strong>
                <span className="meta-text">{thread.last_message}</span>
                {thread.unread_count > 0 && (
                  <span className="unread-badge">{thread.unread_count}</span>
                )}
              </button>
            ))
          )}
        </aside>

        <section className="chat-panel">
          {selectedUserId ? (
            <>
              <div className="chat-panel-header">
                <h2>{activeThread?.other_user_name ?? 'Conversation'}</h2>
                {listingTitle && <p className="meta-text">Re: {listingTitle}</p>}
              </div>
              <div className="chat-messages" ref={messagesRef} aria-live="polite" aria-relevant="additions text">
                {focusMessageMissing && <p className="chat-notice" role="status">This message is no longer available in this conversation.</p>}
                {hasOlderMessages && (
                  <button type="button" className="load-older-messages" onClick={() => void handleLoadOlder()} disabled={loadingOlder}>
                    {loadingOlder ? 'Loading older messages…' : 'Load older messages'}
                  </button>
                )}
                {messages.map((message) => {
                  const isMine = message.sender_id === user?.id;
                  return (
                    <div
                      key={message.id}
                      data-message-id={message.id}
                      className={`chat-message ${isMine ? 'mine' : 'theirs'}`}
                    >
                      <div className="chat-message-meta">
                        {isMine ? 'You' : message.sender_name ?? 'User'} ·{' '}
                        {new Date(message.created_at).toLocaleString()}
                      </div>
                      <p>{message.body}</p>
                    </div>
                  );
                })}
              </div>
              <form className="chat-compose" onSubmit={handleSend}>
                <textarea
                  value={body}
                  onChange={(e) => setBody(e.target.value)}
                  placeholder="Write a message..."
                  rows={3}
                  required
                />
                <button type="submit" disabled={sending}>
                  {sending ? 'Sending...' : 'Send message'}
                </button>
              </form>
            </>
          ) : (
            <div className="empty-state chat-empty">
              Select a conversation or contact a farmer from a listing.
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
