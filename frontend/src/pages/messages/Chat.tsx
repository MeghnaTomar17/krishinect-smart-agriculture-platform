import React, { useCallback, useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { getErrorMessage } from '../../services/api';
import { cropService } from '../../services/cropService';
import { messageService } from '../../services/messageService';
import type { ConversationSummary, Message } from '../../types/message';

export default function Chat(): React.ReactElement {
  const { user } = useAuth();
  const [searchParams, setSearchParams] = useSearchParams();
  const [threads, setThreads] = useState<ConversationSummary[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [selectedUserId, setSelectedUserId] = useState<string | null>(searchParams.get('with'));
  const [listingId, setListingId] = useState<string | null>(searchParams.get('listing'));
  const [listingTitle, setListingTitle] = useState<string | null>(null);
  const [body, setBody] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);

  const loadThreads = useCallback(async () => {
    const data = await messageService.getThreads();
    setThreads(data);
  }, []);

  const loadConversation = useCallback(async (otherUserId: string) => {
    const data = await messageService.getConversation(otherUserId);
    setMessages(data);
  }, []);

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
      {error && <div className="form-error">{error}</div>}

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
              <div className="chat-messages">
                {messages.map((message) => {
                  const isMine = message.sender_id === user?.id;
                  return (
                    <div
                      key={message.id}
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
