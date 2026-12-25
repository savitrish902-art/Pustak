import React, { useState } from 'react';
import { libraryService } from '../../services/libraryService';
import { BookCondition, InventoryItem } from '../../types/library';

interface Props {
  item: InventoryItem;
  onCancel: () => void;
  onSaved: (item: InventoryItem) => void;
}

export const InventoryEditor: React.FC<Props> = ({ item, onCancel, onSaved }) => {
  const [total, setTotal] = useState(String(item.total_copies));
  const [rate, setRate] = useState(String(item.rental_price_per_day));
  const [deposit, setDeposit] = useState(String(item.security_deposit));
  const [condition, setCondition] = useState<BookCondition>(item.condition);
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    setError('');
    setSaving(true);
    try {
      const updated = await libraryService.updateInventory(item.id, {
        total_copies: Number(total), rental_price_per_day: Number(rate),
        security_deposit: Number(deposit), condition,
      });
      onSaved(updated);
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Could not save stock. Refresh and check the values.');
    } finally {
      setSaving(false);
    }
  };

  return <form onSubmit={save} style={{ background: '#fff', padding: '20px', border: '1px solid #dbeafe',
    borderRadius: '10px', display: 'grid', gap: '12px', marginBottom: '16px' }}>
    <h3 style={{ margin: 0 }}>Edit stock for {item.book.title}</h3>
    <label>Total copies <input type="number" min="1" step="1" required value={total} onChange={e => setTotal(e.target.value)} /></label>
    <label>Daily rent ₹ <input type="number" min="0.01" step="0.01" required value={rate} onChange={e => setRate(e.target.value)} /></label>
    <label>Deposit ₹ <input type="number" min="0" step="0.01" required value={deposit} onChange={e => setDeposit(e.target.value)} /></label>
    <label>Condition <select value={condition} onChange={e => setCondition(e.target.value as BookCondition)}>
      <option value="new">New</option><option value="good">Good</option><option value="fair">Fair</option>
    </select></label>
    <small>Available copies are calculated automatically from current rentals.</small>
    {error && <p role="alert" style={{ color: '#b91c1c', margin: 0 }}>{error}</p>}
    <div style={{ display: 'flex', gap: '8px' }}>
      <button type="submit" disabled={saving}>{saving ? 'Saving…' : 'Save stock'}</button>
      <button type="button" disabled={saving} onClick={onCancel}>Cancel</button>
    </div>
  </form>;
};
