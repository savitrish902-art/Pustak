import { useEffect, useRef, useState } from 'react';
import api from '../services/api';
import { Book } from '../types/library';

export function useSavedBooks(userId?: string) {
  const [books, setBooks] = useState<Book[]>([]);
  const [error, setError] = useState('');
  const [pending, setPending] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);
  const generation = useRef(0);

  useEffect(() => {
    const current = ++generation.current;
    setBooks([]);
    setError('');
    setPending([]);
    setLoading(!!userId);
    if (userId) {
      api.get<Book[]>('/saved-books/').then(({ data }) => {
        if (current === generation.current) setBooks(data);
      }).catch(() => {
        if (current === generation.current) setError('Could not load your reading list. Refresh to try again.');
      }).finally(() => {
        if (current === generation.current) setLoading(false);
      });
    }
    return () => { generation.current++; };
  }, [userId]);

  const toggle = async (book: Book) => {
    if (!userId || pending.includes(book.id)) return;
    const current = generation.current;
    const saved = books.some(item => item.id === book.id);
    setPending(ids => [...ids, book.id]);
    setError('');
    try {
      if (saved) await api.delete(`/saved-books/${book.id}`);
      else await api.put(`/saved-books/${book.id}`);
      if (current === generation.current) {
        setBooks(items => saved ? items.filter(item => item.id !== book.id) : [book, ...items.filter(item => item.id !== book.id)]);
      }
    } catch {
      if (current === generation.current) setError('Could not update your reading list. Please try again.');
    } finally {
      if (current === generation.current) setPending(ids => ids.filter(id => id !== book.id));
    }
  };
  return { books, error, pending, loading, toggle };
}
