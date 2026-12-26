import { api } from './api';
import type { Notification } from '../types/notification';

export interface NotificationPage {
  items: Notification[];
  hasMore: boolean;
}

export const notificationService = {
  async list(unreadOnly = false): Promise<Notification[]> {
    const { data } = await api.get<Notification[]>('/api/v1/notifications', { params: { unread_only: unreadOnly } });
    return data;
  },
  async listPage(offset = 0, limit = 20): Promise<NotificationPage> {
    const { data, headers } = await api.get<Notification[]>('/api/v1/notifications', {
      params: { offset, limit },
    });
    return {
      items: data,
      hasMore: String(headers['x-has-more'] ?? 'false').toLowerCase() === 'true',
    };
  },
  async getUnreadCount(): Promise<number> {
    const { data } = await api.get<{ unread_count: number }>('/api/v1/notifications/unread-count');
    return data.unread_count;
  },
  async markRead(id: string): Promise<Notification> {
    const { data } = await api.patch<Notification>(`/api/v1/notifications/${id}/read`);
    return data;
  },
  async markAllRead(): Promise<number> {
    const { data } = await api.patch<{ updated_count: number }>('/api/v1/notifications/read-all');
    return data.updated_count;
  },
};
