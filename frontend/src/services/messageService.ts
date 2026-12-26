import { api } from './api';
import type { ConversationPage, ConversationSummary, Message, MessageCursor, SendMessagePayload } from '../types/message';

export const messageService = {
  async sendMessage(payload: SendMessagePayload): Promise<Message> {
    const { data } = await api.post<Message>('/api/v1/messages', payload);
    return data;
  },

  async getThreads(): Promise<ConversationSummary[]> {
    const { data } = await api.get<ConversationSummary[]>('/api/v1/messages/threads');
    return data;
  },

  async getConversation(otherUserId: string): Promise<Message[]> {
    const page = await this.getConversationPage(otherUserId);
    return page.messages;
  },

  async getConversationPage(
    otherUserId: string,
    cursor?: MessageCursor | null,
    limit = 50,
  ): Promise<ConversationPage> {
    const { data, headers } = await api.get<Message[]>(`/api/v1/messages/with/${otherUserId}`, {
      params: {
        limit,
        before_created_at: cursor?.beforeCreatedAt,
        before_id: cursor?.beforeId,
      },
    });
    const hasMore = String(headers['x-has-more'] ?? 'false').toLowerCase() === 'true';
    const beforeCreatedAt = headers['x-next-before-created-at'];
    const beforeId = headers['x-next-before-id'];
    return {
      messages: data,
      hasMore,
      nextCursor: hasMore && typeof beforeCreatedAt === 'string' && typeof beforeId === 'string'
        ? { beforeCreatedAt, beforeId }
        : null,
    };
  },

  async markRead(messageId: string): Promise<Message> {
    const { data } = await api.patch<Message>(`/api/v1/messages/${messageId}/read`);
    return data;
  },
};
