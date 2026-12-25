import api from './api';

export interface NotificationItem {
  id: string;
  rental_id: string;
  event: string;
  message: string;
  created_at: string;
  read_at: string | null;
}

export const notificationService = {
  async list(offset = 0) {
    const response = await api.get<{ items: NotificationItem[]; unread_count: number }>('/notifications/', { params: { offset, limit: 50 } });
    return response.data;
  },
  async read(id: string) { await api.post(`/notifications/${id}/read`); },
  async readAll() { await api.post('/notifications/read-all'); },
};
