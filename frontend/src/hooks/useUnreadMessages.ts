import { useCallback, useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { messageService } from '../services/messageService';

export function useUnreadMessages() {
  const { isAuthenticated } = useAuth();
  const [unreadCount, setUnreadCount] = useState(0);

  const refresh = useCallback(async () => {
    if (!isAuthenticated) {
      setUnreadCount(0);
      return;
    }
    try {
      const threads = await messageService.getThreads();
      setUnreadCount(threads.reduce((sum, thread) => sum + thread.unread_count, 0));
    } catch {
      setUnreadCount(0);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return { unreadCount, refreshUnread: refresh };
}
