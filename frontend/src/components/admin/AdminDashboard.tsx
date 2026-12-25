import React, { useEffect, useState } from 'react';
import { Check, RefreshCw, ShieldCheck, X } from 'lucide-react';
import { libraryService } from '../../services/libraryService';
import { Library } from '../../types/library';
import { rentalService } from '../../services/rentalService';

export const AdminDashboard: React.FC = () => {
  const [libraries, setLibraries] = useState<Library[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [savingId, setSavingId] = useState<string | null>(null);
  const [paymentReviews, setPaymentReviews] = useState<Awaited<ReturnType<typeof rentalService.getTestPaymentReview>>>([]);

  const refresh = async () => {
    setLoading(true); setError(null);
    try {
      const [libs, reviews] = await Promise.all([libraryService.getAllForAdmin(), rentalService.getTestPaymentReview()]);
      setLibraries(libs); setPaymentReviews(reviews);
    }
    catch (err: any) { setError(err.response?.data?.detail || 'Could not load library reviews.'); }
    finally { setLoading(false); }
  };

  useEffect(() => { refresh(); }, []);

  const updateStatus = async (library: Library, status: Library['status']) => {
    setSavingId(library.id); setError(null);
    try {
      const updated = await libraryService.reviewLibrary(library, status);
      setLibraries((items) => items.map((item) => item.id === updated.id ? updated : item));
    } catch (err: any) { setError(err.response?.data?.detail || 'Could not update library status.'); }
    finally { setSavingId(null); }
  };

  return <section style={{ display: 'grid', gap: 18 }}>
    {paymentReviews.length > 0 && <div style={cardStyle}><div>
      <h3>Test payments awaiting manual refund</h3>
      <p>Review these payments in the Razorpay test dashboard. Refunds are not sent automatically.</p>
      {paymentReviews.map(item => <p key={item.order_id}>{item.payment_id} · ₹{(item.refund_paise / 100).toFixed(2)} · {item.status}</p>)}
    </div></div>}
    <header style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
      <div><h2 style={{ margin: 0, color: '#111827' }}>Library review</h2><p style={{ color: '#6b7280' }}>Approve libraries before they appear in nearby discovery.</p></div>
      <button onClick={refresh} style={buttonStyle}><RefreshCw size={16} /> Refresh</button>
    </header>
    {error && <p role="alert" style={{ color: '#b91c1c' }}>{error}</p>}
    {loading ? <p>Loading libraries…</p> : libraries.length === 0 ? <p>No libraries have registered yet.</p> : libraries.map((library) => <article key={library.id} style={cardStyle}>
      <div><h3 style={{ margin: '0 0 6px' }}>{library.name}</h3><p style={{ margin: 0, color: '#4b5563' }}>{library.address}</p>
        <small style={{ color: '#6b7280' }}>Owner {library.owner_id} · {library.phone || 'No phone'} · Status: <strong>{library.status}</strong></small></div>
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        {library.status !== 'approved' && <button disabled={savingId === library.id} onClick={() => updateStatus(library, 'approved')} style={{ ...buttonStyle, background: '#15803d', color: 'white' }}><Check size={15} /> Approve</button>}
        {library.status !== 'suspended' && <button disabled={savingId === library.id} onClick={() => updateStatus(library, 'suspended')} style={{ ...buttonStyle, color: '#b91c1c' }}><X size={15} /> Suspend</button>}
        {library.status === 'suspended' && <button disabled={savingId === library.id} onClick={() => updateStatus(library, 'pending')} style={buttonStyle}><ShieldCheck size={15} /> Restore to review</button>}
      </div>
    </article>)}
  </section>;
};

const cardStyle: React.CSSProperties = { display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 16, flexWrap: 'wrap', background: 'white', border: '1px solid #e5e7eb', borderRadius: 10, padding: 18 };
const buttonStyle: React.CSSProperties = { display: 'inline-flex', alignItems: 'center', gap: 6, padding: '8px 12px', border: '1px solid #d1d5db', borderRadius: 7, background: 'white', cursor: 'pointer', fontWeight: 600 };
