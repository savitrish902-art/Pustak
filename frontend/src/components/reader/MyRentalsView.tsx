import React, { useState, useEffect } from 'react';
import { rentalService } from '../../services/rentalService';
import { RentalOrder, RentalStatus } from '../../types/rental';
import {
  BookOpen,
  Calendar,
  KeyRound,
  ShieldCheck,
  Building2,
  MapPin,
  Clock,
  Loader2,
  RefreshCw,
  RotateCcw,
} from 'lucide-react';

export const MyRentalsView: React.FC = () => {
  const [rentals, setRentals] = useState<RentalOrder[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [actionId, setActionId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchRentals = async () => {
    setIsLoading(true);
    try {
      const data = await rentalService.getMyRentals();
      setRentals(data);
    } catch (err) {
      console.error('Failed to fetch rentals:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const requestReturn = async (id: string) => {
    setActionId(id); setError(null);
    try { await rentalService.requestReturn(id); await fetchRentals(); }
    catch (err: any) { setError(err.response?.data?.detail || 'Could not request a return.'); }
    finally { setActionId(null); }
  };

  const cancelOrder = async (id: string) => {
    setActionId(id); setError(null);
    try { await rentalService.cancelRental(id); await fetchRentals(); }
    catch (err: any) { setError(err.response?.data?.detail || 'Could not cancel this order.'); }
    finally { setActionId(null); }
  };

  useEffect(() => {
    fetchRentals();
  }, []);

  const getStatusBadge = (status: RentalStatus) => {
    switch (status) {
      case 'requested':
        return { label: 'Order Requested (Pending Library Packing)', bg: '#fef3c7', color: '#92400e' };
      case 'confirmed':
        return { label: 'Packed & Awaiting Driver', bg: '#d7e4d0', color: '#31563e' };
      case 'out_for_delivery':
        return { label: 'Out for Doorstep Delivery', bg: '#fef08a', color: '#854d0e' };
      case 'active':
        return { label: 'Active Loan (Reading Period)', bg: '#dcfce7', color: '#166534' };
      case 'return_requested':
        return { label: 'Return Pickup Requested', bg: '#ffedd5', color: '#9a3412' };
      case 'returned':
        return { label: 'Returned (Under Inspection)', bg: '#e0e7ff', color: '#3730a3' };
      case 'completed':
        return { label: 'Completed', bg: '#ecfdf5', color: '#065f46' };
      default:
        return { label: status, bg: '#f3f4f6', color: '#374151' };
    }
  };

  if (isLoading) {
    return (
      <div style={styles.loadingWrap}>
        <Loader2 size={32} className="animate-spin" color="#6542a6" />
        <p style={{ marginTop: '12px', color: '#6b7280' }}>Loading your rental orders...</p>
      </div>
    );
  }

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <div>
          <h2 style={styles.title}>My Book Rentals</h2>
          <p style={styles.subtitle}>Track your active loans, delivery OTPs, and return dates.</p>
        </div>
        <button onClick={fetchRentals} style={styles.refreshBtn}>
          <RefreshCw size={15} /> Refresh Orders
        </button>
      </div>
      {error && <p role="alert" style={{ color: '#b91c1c' }}>{error}</p>}

      {rentals.length === 0 ? (
        <div style={styles.emptyCard}>
          <BookOpen size={44} color="#9ca3af" />
          <h3 style={styles.emptyTitle}>You haven't rented any books yet</h3>
          <p style={styles.emptyText}>
            Browse the nearby catalog and choose a book to start your first doorstep rental!
          </p>
        </div>
      ) : (
        <div style={styles.list}>
          {rentals.map((r) => {
            const statusBadge = getStatusBadge(r.status);
            return (
              <div key={r.id} style={styles.rentalCard}>
                <div style={styles.cardHeader}>
                  <div>
                    <h3 style={styles.bookTitle}>{r.book_title || 'Book Loan'}</h3>
                    <p style={styles.bookAuthor}>{r.book_author ? `by ${r.book_author}` : ''}</p>
                  </div>
                  <span
                    style={{
                      ...styles.statusBadge,
                      backgroundColor: statusBadge.bg,
                      color: statusBadge.color,
                    }}
                  >
                    {statusBadge.label}
                  </span>
                </div>

                <div style={styles.gridDetails}>
                  <div style={styles.detailCol}>
                    <div style={styles.detailItem}>
                      <Building2 size={15} color="#6b7280" />
                      <span>{r.library_name || 'Neighborhood Library'}</span>
                    </div>
                    <div style={styles.detailItem}>
                      <MapPin size={15} color="#6b7280" />
                      <span>{r.delivery_address}</span>
                    </div>
                    <div style={styles.detailItem}>
                      <Calendar size={15} color="#6b7280" />
                      <span>Duration: <strong>{r.rental_days} Days</strong></span>
                    </div>
                  </div>

                  {/* OTP Card */}
                  {r.delivery_otp && (r.status === 'requested' || r.status === 'confirmed' || r.status === 'out_for_delivery') && <div style={styles.otpCol}>
                    <div style={styles.otpCard}>
                      <div style={styles.otpCardLabel}>
                        <KeyRound size={14} /> Doorstep Delivery OTP
                      </div>
                      <div style={styles.otpNumber}>{r.delivery_otp}</div>
                      <span style={styles.otpHint}>Give to delivery partner on arrival</span>
                    </div>
                  </div>}
                  {r.return_otp && r.status === 'return_requested' && <div style={styles.otpCol}><div style={styles.otpCard}>
                    <div style={styles.otpCardLabel}><KeyRound size={14} /> Return pickup OTP</div>
                    <div style={styles.otpNumber}>{r.return_otp}</div>
                    <span style={styles.otpHint}>Give this code to the courier at pickup</span>
                  </div></div>}
                </div>
                {r.status === 'active' && <button disabled={actionId === r.id} onClick={() => requestReturn(r.id)} style={styles.refreshBtn}>
                  <RotateCcw size={15} /> {actionId === r.id ? 'Requesting…' : 'Request book return'}
                </button>}
                {(r.status === 'requested' || r.status === 'confirmed') && <button disabled={actionId === r.id} onClick={() => cancelOrder(r.id)} style={styles.refreshBtn}>
                  {actionId === r.id ? 'Cancelling…' : 'Cancel order'}
                </button>}
                {r.transactions?.filter(t => t.type === 'deposit_refund').map((t, index) =>
                  <p key={index}>Refund ₹{t.amount.toFixed(2)} · {t.status === 'pending' ? 'Pending manual test processing' : t.status}</p>)}

                {/* Financial Summary */}
                <div style={styles.financialRow}>
                  <div>
                    <span style={styles.finLabel}>Daily Rate: </span>
                    <strong style={{ color: '#15803d' }}>₹{r.daily_rate.toFixed(2)}/day</strong>
                  </div>
                  <div>
                    <span style={styles.finLabel}>Deposit Held: </span>
                    <span style={{ color: '#059669', display: 'inline-flex', alignItems: 'center', gap: '2px' }}>
                      <ShieldCheck size={13} /> ₹{r.security_deposit.toFixed(2)}
                    </span>
                  </div>
                  <div>
                    <span style={styles.finLabel}>Total Paid: </span>
                    <strong>₹{r.total_paid.toFixed(2)}</strong>
                  </div>
                  <div style={styles.orderDate}>
                    <Clock size={13} /> Placed on {new Date(r.created_at).toLocaleDateString()}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};

const styles: { [key: string]: React.CSSProperties } = {
  container: {
    display: 'flex',
    flexDirection: 'column',
    gap: '20px',
  },
  header: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: '12px',
  },
  title: {
    fontSize: '1.4rem',
    fontWeight: 800,
    color: '#111827',
    margin: 0,
  },
  subtitle: {
    fontSize: '0.85rem',
    color: '#6b7280',
    marginTop: '2px',
  },
  refreshBtn: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    padding: '8px 14px',
    backgroundColor: '#ffffff',
    border: '1px solid #d1d5db',
    borderRadius: '6px',
    fontSize: '0.85rem',
    fontWeight: 600,
    color: '#374151',
    cursor: 'pointer',
  },
  loadingWrap: {
    padding: '60px 0',
    textAlign: 'center',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
  },
  emptyCard: {
    backgroundColor: '#ffffff',
    borderRadius: '12px',
    border: '2px dashed #e5e7eb',
    padding: '48px 24px',
    textAlign: 'center',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
  },
  emptyTitle: {
    fontSize: '1.1rem',
    fontWeight: 700,
    color: '#374151',
    marginTop: '12px',
  },
  emptyText: {
    fontSize: '0.9rem',
    color: '#6b7280',
    maxWidth: '400px',
    margin: '6px auto 0 auto',
  },
  list: {
    display: 'flex',
    flexDirection: 'column',
    gap: '16px',
  },
  rentalCard: {
    backgroundColor: '#ffffff',
    borderRadius: '12px',
    border: '1px solid #e5e7eb',
    padding: '20px',
    boxShadow: '0 1px 3px rgba(0, 0, 0, 0.05)',
    display: 'flex',
    flexDirection: 'column',
    gap: '14px',
  },
  cardHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    flexWrap: 'wrap',
    gap: '10px',
    borderBottom: '1px solid #f3f4f6',
    paddingBottom: '12px',
  },
  bookTitle: {
    fontSize: '1.15rem',
    fontWeight: 800,
    color: '#111827',
    margin: 0,
  },
  bookAuthor: {
    fontSize: '0.85rem',
    color: '#6b7280',
    marginTop: '2px',
  },
  statusBadge: {
    padding: '5px 12px',
    borderRadius: '9999px',
    fontSize: '0.78rem',
    fontWeight: 700,
  },
  gridDetails: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(min(260px, 100%), 1fr))',
    gap: '16px',
    alignItems: 'center',
  },
  detailCol: {
    display: 'flex',
    flexDirection: 'column',
    gap: '8px',
  },
  detailItem: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    fontSize: '0.88rem',
    color: '#4b5563',
  },
  otpCol: {
    display: 'flex',
    justifyContent: 'flex-end',
  },
  otpCard: {
    backgroundColor: '#fef3c7',
    border: '2px dashed #f59e0b',
    borderRadius: '8px',
    padding: '12px 18px',
    textAlign: 'center',
    minWidth: '200px',
  },
  otpCardLabel: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '4px',
    fontSize: '0.72rem',
    fontWeight: 700,
    color: '#92400e',
    textTransform: 'uppercase',
  },
  otpNumber: {
    fontSize: '1.8rem',
    fontWeight: 900,
    letterSpacing: '0.15em',
    color: '#78350f',
    margin: '4px 0',
  },
  otpHint: {
    fontSize: '0.7rem',
    color: '#92400e',
  },
  financialRow: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: '12px',
    paddingTop: '12px',
    borderTop: '1px solid #f3f4f6',
    fontSize: '0.85rem',
  },
  finLabel: {
    color: '#6b7280',
  },
  orderDate: {
    display: 'flex',
    alignItems: 'center',
    gap: '4px',
    color: '#9ca3af',
    fontSize: '0.8rem',
  },
};
