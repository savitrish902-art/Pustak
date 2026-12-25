import { useCallback, useEffect, useRef, useState } from 'react';
import { notificationService, NotificationItem } from '../services/notificationService';

export function useNotifications(userId?: string) {
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [unread, setUnread] = useState(0);
  const [error, setError] = useState('');
  const [hasMore, setHasMore] = useState(false);
  const request = useRef(0);

  const refresh = useCallback(async () => {
    if (!userId) return;
    const version = ++request.current;
    try {
      const data = await notificationService.list();
      if (version !== request.current) return;
      setItems(previous => {
        if (previous.length <= 50) return data.items;
        const firstIds = new Set(data.items.map(item => item.id));
        return [...data.items, ...previous.filter(item => !firstIds.has(item.id))];
      });
      setUnread(data.unread_count);
      setHasMore(previous => previous || data.items.length === 50);
      setError('');
    } catch {
      if (version === request.current) setError('Could not load notifications. Please try again.');
    }
  }, [userId]);

  useEffect(() => {
    setItems([]); setUnread(0); setError(''); setHasMore(false);
    if (!userId) return;
    void refresh();
    const timer = window.setInterval(() => void refresh(), 30000);
    return () => { window.clearInterval(timer); ++request.current; };
  }, [userId, refresh]);

  const markRead = async (id?: string) => {
    try {
      if (id) await notificationService.read(id);
      else await notificationService.readAll();
      const readAt = new Date().toISOString();
      setItems(previous => previous.map(item => !id || item.id === id ? { ...item, read_at: item.read_at || readAt } : item));
      await refresh();
    } catch { setError('Could not mark notifications as read. Please try again.'); }
  };

  const loadMore = async () => {
    const version = ++request.current;
    try {
      const data = await notificationService.list(items.length);
      if (version !== request.current) return;
      setItems(previous => {
        const ids = new Set(previous.map(item => item.id));
        return [...previous, ...data.items.filter(item => !ids.has(item.id))];
      });
      setUnread(data.unread_count);
      setHasMore(data.items.length === 50);
      setError('');
    } catch { if (version === request.current) setError('Could not load more notifications.'); }
  };
  return { items, unread, error, hasMore, refresh, markRead, loadMore };
}
