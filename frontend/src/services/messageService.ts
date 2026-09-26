import { api } from './api';
import type { ConversationSummary, Message, SendMessagePayload } from '../types/message';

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
    const { data } = await api.get<Message[]>(`/api/v1/messages/with/${otherUserId}`);
    return data;
  },

  async markRead(messageId: string): Promise<Message> {
    const { data } = await api.patch<Message>(`/api/v1/messages/${messageId}/read`);
    return data;
  },
};
