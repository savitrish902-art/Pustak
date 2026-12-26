import React, { useEffect, useState } from 'react';
import { NearbyStockInfo } from '../../services/bookService';
import { Book } from '../../types/library';
import { rentalService } from '../../services/rentalService';
import { checkoutRazorpayTest } from '../../services/razorpayTest';
import { RentalOrder } from '../../types/rental';
import {
  CreditCard,
  X,
  Calendar,
  MapPin,
  CheckCircle2,
  KeyRound,
  ShieldCheck,
  Truck,
  Loader2,
  AlertCircle,
} from 'lucide-react';

interface RentalCheckoutModalProps {
  isOpen: boolean;
  onClose: () => void;
  book: Book;
  stockInfo: NearbyStockInfo;
  defaultAddress?: string;
  onOrderSuccess: (order: RentalOrder) => void;
}

export const RentalCheckoutModal: React.FC<RentalCheckoutModalProps> = ({
  isOpen,
  onClose,
  book,
  stockInfo,
  defaultAddress = '',
  onOrderSuccess,
}) => {
  const [rentalDays, setRentalDays] = useState<number>(14);
  const [address, setAddress] = useState<string>(defaultAddress || 'Flat 4B, Sector 62, Noida');
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [completedOrder, setCompletedOrder] = useState<RentalOrder | null>(null);
  const [paymentMode, setPaymentMode] = useState<'simulated' | 'razorpay_test' | null>(null);
  useEffect(() => {
    if (isOpen) rentalService.getPaymentMode().then(setPaymentMode).catch(() => setError('Could not load payment settings. Reopen checkout to try again.'));
  }, [isOpen]);

  if (!isOpen) return null;

  // Real-time pricing calculations
  const rentalFee = Math.round(stockInfo.rental_price_per_day * rentalDays * 100) / 100;
  const securityDeposit = stockInfo.security_deposit;
  const deliveryFee = 30.0;
  const totalPayable = Math.round((rentalFee + securityDeposit + deliveryFee) * 100) / 100;

  const handleSimulatePayment = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      const payload = {
        inventory_id: stockInfo.inventory_id,
        rental_days: rentalDays,
        delivery_address: address,
      };
      const order = paymentMode === 'razorpay_test' ? await checkoutRazorpayTest(payload) : await rentalService.placeRental(payload);
      setCompletedOrder(order);
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to complete rental checkout.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div style={styles.overlay}>
      <div className="modal-surface" style={styles.modal}>
        {completedOrder ? (
          /* Order Success View */
          <div style={styles.successCard}>
            <div style={styles.successIconCircle}>
              <CheckCircle2 size={44} color="#059669" />
            </div>
            <h3 style={styles.successTitle}>Rental Order Placed!</h3>
            <p style={styles.successSubtitle}>
              Your {paymentMode === 'razorpay_test' ? 'test' : 'simulated'} payment of <strong>₹{completedOrder.total_paid.toFixed(2)}</strong> was successful.
            </p>

            <div style={styles.otpNoticeBox}>
              <div style={styles.otpLabel}>
                <KeyRound size={16} /> Your Secret Doorstep Delivery OTP:
              </div>
              <div style={styles.otpCode}>{completedOrder.delivery_otp}</div>
              <p style={styles.otpHelp}>
                Give this 4-digit OTP to the delivery partner when they arrive at your door to confirm delivery.
              </p>
            </div>

            <div style={styles.orderDetails}>
              <div style={styles.orderRow}>
                <span style={styles.orderLabel}>Order ID:</span>
                <span style={styles.orderVal}>{completedOrder.id.slice(0, 8)}...</span>
              </div>
              <div style={styles.orderRow}>
                <span style={styles.orderLabel}>Book:</span>
                <span style={styles.orderVal}>{book.title}</span>
              </div>
              <div style={styles.orderRow}>
                <span style={styles.orderLabel}>Fulfilling Library:</span>
                <span style={styles.orderVal}>{stockInfo.library_name}</span>
              </div>
              <div style={styles.orderRow}>
                <span style={styles.orderLabel}>Refundable Deposit:</span>
                <span style={{ ...styles.orderVal, color: '#059669' }}>
                  ₹{completedOrder.security_deposit.toFixed(2)} (Refunded upon return)
                </span>
              </div>
            </div>

            <button onClick={() => { onOrderSuccess(completedOrder); onClose(); }} style={styles.doneBtn}>
              View My Rentals
            </button>
          </div>
        ) : (
          /* Checkout View */
          <div>
            <div style={styles.modalHeader}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <CreditCard size={22} color="#6542a6" />
                <h3 style={styles.modalTitle}>Rent Book Checkout</h3>
              </div>
              <button onClick={onClose} style={styles.closeBtn}>
                <X size={20} />
              </button>
            </div>

            {error && (
              <div style={styles.errorAlert}>
                <AlertCircle size={18} color="#b91c1c" />
                <span style={styles.errorText}>{error}</span>
              </div>
            )}

            {/* Selected Book Summary */}
            <div style={styles.bookSummary}>
              <div>
                <h4 style={styles.bookTitle}>{book.title}</h4>
                <p style={styles.bookAuthor}>by {book.author}</p>
                <div style={styles.libTag}>
                  🏛️ {stockInfo.library_name} • 📍 {stockInfo.distance_km.toFixed(1)} km away
                </div>
              </div>
            </div>

            <form onSubmit={handleSimulatePayment} style={styles.form}>
              {/* Duration Selector */}
              <div style={styles.formGroup}>
                <label style={styles.label}>
                  <Calendar size={14} /> Select Rental Duration:
                </label>
                <div style={styles.durationRow}>
                  {[7, 14, 30].map((days) => (
                    <button
                      key={days}
                      type="button"
                      onClick={() => setRentalDays(days)}
                      style={{
                        ...styles.durationBtn,
                        borderColor: rentalDays === days ? '#6542a6' : '#e5e7eb',
                        backgroundColor: rentalDays === days ? '#eae0fa' : '#ffffff',
                        color: rentalDays === days ? '#244c36' : '#374151',
                      }}
                    >
                      <span style={{ fontWeight: 700, fontSize: '1rem' }}>{days} Days</span>
                      <span style={{ fontSize: '0.75rem', color: '#6b7280' }}>
                        ₹{(stockInfo.rental_price_per_day * days).toFixed(2)}
                      </span>
                    </button>
                  ))}
                </div>
              </div>

              {/* Delivery Address */}
              <div style={styles.formGroup}>
                <label style={styles.label}>
                  <MapPin size={14} /> Doorstep Delivery Address:
                </label>
                <input
                  type="text"
                  required
                  value={address}
                  onChange={(e) => setAddress(e.target.value)}
                  placeholder="Street address, apartment, locality"
                  style={styles.input}
                />
              </div>

              {/* Transparent Bill Breakdown */}
              <div style={styles.billCard}>
                <div style={styles.billHeading}>Transparent Bill Breakdown</div>
                
                <div style={styles.billRow}>
                  <span>Rental Fee ({rentalDays} days @ ₹{stockInfo.rental_price_per_day.toFixed(2)}/day):</span>
                  <span>₹{rentalFee.toFixed(2)}</span>
                </div>

                <div style={styles.billRow}>
                  <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                    <ShieldCheck size={14} color="#059669" /> Refundable Security Deposit:
                  </span>
                  <span>₹{securityDeposit.toFixed(2)}</span>
                </div>

                <div style={styles.billRow}>
                  <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                    <Truck size={14} color="#6542a6" /> Flat Doorstep Delivery:
                  </span>
                  <span>₹{deliveryFee.toFixed(2)}</span>
                </div>

                <div style={styles.billTotalRow}>
                  <span>Total Payable Now:</span>
                  <span style={styles.totalAmount}>₹{totalPayable.toFixed(2)}</span>
                </div>

                <div style={styles.depositNote}>
                  {paymentMode === 'razorpay_test' ? 'Test refunds require administrator processing after inspection.' :
                    <>ℹ️ The <strong>₹{securityDeposit.toFixed(2)}</strong> security deposit is recorded for refund after inspection.</>}
                </div>
              </div>

              {/* Submit / Pay Button */}
              <button type="submit" disabled={isSubmitting || !paymentMode} style={styles.payBtn}>
                {isSubmitting ? (
                  <span style={styles.btnContent}>
                    <Loader2 size={18} className="animate-spin" /> Processing Demo Payment...
                  </span>
                ) : (
                  `Pay ₹${totalPayable.toFixed(2)} (${paymentMode === 'razorpay_test' ? 'Razorpay Test' : 'Simulated Gateway'})`
                )}
              </button>
            </form>
          </div>
        )}
      </div>
    </div>
  );
};

const styles: { [key: string]: React.CSSProperties } = {
  overlay: {
    position: 'fixed',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.55)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 1100,
    padding: '16px',
  },
  modal: {
    backgroundColor: '#ffffff',
    borderRadius: '12px',
    maxWidth: '540px',
    width: '100%',
    maxHeight: '90vh',
    overflowY: 'auto',
    padding: '28px',
    boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.1)',
  },
  modalHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '16px',
    paddingBottom: '12px',
    borderBottom: '1px solid #e5e7eb',
  },
  modalTitle: {
    fontSize: '1.25rem',
    fontWeight: 700,
    color: '#111827',
  },
  closeBtn: {
    background: 'none',
    border: 'none',
    cursor: 'pointer',
    color: '#6b7280',
  },
  errorAlert: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    backgroundColor: '#fef2f2',
    border: '1px solid #fecaca',
    borderRadius: '6px',
    padding: '10px 14px',
    marginBottom: '16px',
  },
  errorText: {
    fontSize: '0.85rem',
    color: '#991b1b',
  },
  bookSummary: {
    backgroundColor: '#f9fafb',
    border: '1px solid #e5e7eb',
    borderRadius: '8px',
    padding: '14px',
    marginBottom: '20px',
  },
  bookTitle: {
    fontSize: '1.05rem',
    fontWeight: 700,
    color: '#111827',
  },
  bookAuthor: {
    fontSize: '0.85rem',
    color: '#6b7280',
    marginTop: '2px',
  },
  libTag: {
    fontSize: '0.8rem',
    color: '#6542a6',
    fontWeight: 600,
    marginTop: '6px',
  },
  form: {
    display: 'flex',
    flexDirection: 'column',
    gap: '18px',
  },
  formGroup: {
    display: 'flex',
    flexDirection: 'column',
    gap: '6px',
  },
  label: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    fontSize: '0.85rem',
    fontWeight: 600,
    color: '#374151',
  },
  durationRow: {
    display: 'grid',
    gridTemplateColumns: 'repeat(3, 1fr)',
    gap: '10px',
  },
  durationBtn: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    padding: '12px 8px',
    borderRadius: '8px',
    border: '2px solid #e5e7eb',
    cursor: 'pointer',
    transition: 'all 0.15s',
  },
  input: {
    padding: '10px 12px',
    borderRadius: '6px',
    border: '1px solid #d1d5db',
    fontSize: '0.9rem',
    outline: 'none',
  },
  billCard: {
    backgroundColor: '#f8fafc',
    border: '1px solid #e2e8f0',
    borderRadius: '8px',
    padding: '16px',
    display: 'flex',
    flexDirection: 'column',
    gap: '10px',
  },
  billHeading: {
    fontSize: '0.85rem',
    fontWeight: 700,
    color: '#475569',
    textTransform: 'uppercase',
    letterSpacing: '0.04em',
    marginBottom: '4px',
  },
  billRow: {
    display: 'flex',
    justifyContent: 'space-between',
    fontSize: '0.88rem',
    color: '#334155',
  },
  billTotalRow: {
    display: 'flex',
    justifyContent: 'space-between',
    fontSize: '1.05rem',
    fontWeight: 800,
    color: '#0f172a',
    paddingTop: '8px',
    borderTop: '1px solid #cbd5e1',
  },
  totalAmount: {
    color: '#15803d',
  },
  depositNote: {
    fontSize: '0.78rem',
    color: '#64748b',
    backgroundColor: '#ffffff',
    padding: '8px 10px',
    borderRadius: '6px',
    border: '1px solid #e2e8f0',
    marginTop: '6px',
  },
  payBtn: {
    marginTop: '6px',
    padding: '13px',
    backgroundColor: '#16a34a',
    color: '#ffffff',
    border: 'none',
    borderRadius: '8px',
    fontSize: '1rem',
    fontWeight: 700,
    cursor: 'pointer',
    transition: 'background-color 0.2s',
  },
  btnContent: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '8px',
  },
  successCard: {
    textAlign: 'center',
    padding: '16px 8px',
  },
  successIconCircle: {
    width: '64px',
    height: '64px',
    backgroundColor: '#ecfdf5',
    borderRadius: '50%',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    margin: '0 auto 16px auto',
  },
  successTitle: {
    fontSize: '1.4rem',
    fontWeight: 800,
    color: '#111827',
    marginBottom: '6px',
  },
  successSubtitle: {
    fontSize: '0.95rem',
    color: '#4b5563',
    marginBottom: '20px',
  },
  otpNoticeBox: {
    backgroundColor: '#fef3c7',
    border: '2px dashed #f59e0b',
    borderRadius: '10px',
    padding: '16px',
    marginBottom: '20px',
  },
  otpLabel: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '6px',
    fontSize: '0.85rem',
    fontWeight: 700,
    color: '#92400e',
    textTransform: 'uppercase',
  },
  otpCode: {
    fontSize: '2.4rem',
    fontWeight: 900,
    letterSpacing: '0.2em',
    color: '#78350f',
    margin: '6px 0',
  },
  otpHelp: {
    fontSize: '0.8rem',
    color: '#92400e',
    margin: 0,
  },
  orderDetails: {
    backgroundColor: '#f9fafb',
    borderRadius: '8px',
    padding: '14px',
    textAlign: 'left',
    marginBottom: '20px',
    display: 'flex',
    flexDirection: 'column',
    gap: '8px',
    fontSize: '0.88rem',
  },
  orderRow: {
    display: 'flex',
    justifyContent: 'space-between',
  },
  orderLabel: {
    color: '#6b7280',
    fontWeight: 500,
  },
  orderVal: {
    fontWeight: 600,
    color: '#111827',
  },
  doneBtn: {
    width: '100%',
    padding: '12px',
    backgroundColor: '#6542a6',
    color: '#ffffff',
    border: 'none',
    borderRadius: '8px',
    fontWeight: 700,
    fontSize: '0.95rem',
    cursor: 'pointer',
  },
};
