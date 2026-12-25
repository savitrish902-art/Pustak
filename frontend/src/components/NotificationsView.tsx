import React from 'react';
import { useNotifications } from '../hooks/useNotifications';

export const NotificationsView: React.FC<{ notifications: ReturnType<typeof useNotifications> }> = ({ notifications }) => {
  const { items, unread, error, hasMore, refresh, markRead, loadMore } = notifications;
  return <section style={{ maxWidth: 760, margin: '0 auto' }}>
    <div style={{ display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
      <h2>Notifications</h2><span>{unread} unread</span>
      <button disabled={!unread} onClick={() => void markRead()}>Mark all as read</button>
      <button onClick={() => void refresh()}>Refresh</button>
    </div>
    {error && <p role="alert" style={{ color: '#b91c1c' }}>{error}</p>}
    {!items.length && !error && <p>No notifications yet. Rental updates will appear here.</p>}
    <div style={{ display: 'grid', gap: 10 }}>
      {items.map(item => <article key={item.id} style={{ padding: 16, borderRadius: 8,
        background: item.read_at ? '#fff' : '#eff6ff', border: '1px solid #dbeafe' }}>
        <strong>{item.message}</strong>
        <p style={{ margin: '6px 0', color: '#475569' }}>Rental {item.rental_id.slice(0, 8)} · {new Date(item.created_at).toLocaleString()}</p>
        {!item.read_at && <button onClick={() => void markRead(item.id)}>Mark as read</button>}
      </article>)}
    </div>
    {hasMore && <button style={{ marginTop: 12 }} onClick={() => void loadMore()}>Load more</button>}
  </section>;
};
