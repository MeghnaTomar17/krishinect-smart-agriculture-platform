import { useCallback, useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { messageService } from '../services/messageService';
import { notificationService } from '../services/notificationService';

export function useUnreadMessages() {
  const { isAuthenticated } = useAuth();
  const [unreadCount, setUnreadCount] = useState(0);
  const [unreadNotificationCount, setUnreadNotificationCount] = useState(0);

  const refresh = useCallback(async () => {
    if (!isAuthenticated) {
      setUnreadCount(0);
      setUnreadNotificationCount(0);
      return;
    }
    const [threadsResult, notificationsResult] = await Promise.allSettled([
      messageService.getThreads(),
      notificationService.getUnreadCount(),
    ]);
    if (threadsResult.status === 'fulfilled') {
      setUnreadCount(threadsResult.value.reduce((sum, thread) => sum + thread.unread_count, 0));
    }
    if (notificationsResult.status === 'fulfilled') setUnreadNotificationCount(notificationsResult.value);
  }, [isAuthenticated]);

  useEffect(() => {
    void refresh();
    const timer = window.setInterval(() => {
      if (document.visibilityState === 'visible') void refresh();
    }, 30_000);
    const refreshWhenVisible = () => {
      if (document.visibilityState === 'visible') void refresh();
    };
    window.addEventListener('focus', refreshWhenVisible);
    document.addEventListener('visibilitychange', refreshWhenVisible);
    window.addEventListener('krishinect:notifications-changed', refreshWhenVisible);
    window.addEventListener('krishinect:messages-changed', refreshWhenVisible);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener('focus', refreshWhenVisible);
      document.removeEventListener('visibilitychange', refreshWhenVisible);
      window.removeEventListener('krishinect:notifications-changed', refreshWhenVisible);
      window.removeEventListener('krishinect:messages-changed', refreshWhenVisible);
    };
  }, [refresh]);

  return { unreadCount, unreadNotificationCount, refreshUnread: refresh };
}
