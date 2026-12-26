import React, { useState, useEffect } from 'react';
import { deliveryService } from '../../services/deliveryService';
import { DeliveryTask } from '../../types/delivery';
import { RentalOrder } from '../../types/rental';
import {
  Truck,
  PackageCheck,
  MapPin,
  Building2,
  KeyRound,
  CheckCircle2,
  Clock,
  AlertCircle,
  ArrowRight,
  RefreshCw,
  Loader2,
  DollarSign,
  Navigation,
} from 'lucide-react';

export const DeliveryPartnerDashboard: React.FC = () => {
  const [availableTasks, setAvailableTasks] = useState<DeliveryTask[]>([]);
  const [activeRuns, setActiveRuns] = useState<RentalOrder[]>([]);
  const [returnTasks, setReturnTasks] = useState<DeliveryTask[]>([]);
  const [activeReturns, setActiveReturns] = useState<RentalOrder[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [actionLoadingId, setActionLoadingId] = useState<string | null>(null);

  // OTP inputs mapped by rental ID
  const [otpInputs, setOtpInputs] = useState<Record<string, string>>({});
  const [errorMessages, setErrorMessages] = useState<Record<string, string>>({});
  const [successNotice, setSuccessNotice] = useState<string | null>(null);

  const fetchData = async () => {
    setIsLoading(true);
    try {
      const [tasks, runs, returns, returnRuns] = await Promise.all([
        deliveryService.getAvailableTasks(),
        deliveryService.getActiveDeliveries(),
        deliveryService.getAvailableReturns(),
        deliveryService.getActiveReturns(),
      ]);
      setAvailableTasks(tasks);
      setActiveRuns(runs);
      setReturnTasks(returns);
      setActiveReturns(returnRuns);
    } catch (err) {
      console.error('Failed to load delivery dashboard data:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleAcceptReturn = async (id: string) => {
    setActionLoadingId(id);
    try { await deliveryService.acceptReturn(id); await fetchData(); }
    catch (err: any) { setErrorMessages((p) => ({ ...p, [id]: err.response?.data?.detail || 'Could not accept return.' })); }
    finally { setActionLoadingId(null); }
  };

  const handleVerifyReturn = async (id: string) => {
    const code = (otpInputs[id] || '').trim();
    if (!/^\d{4}$/.test(code)) { setErrorMessages((p) => ({ ...p, [id]: 'Enter the reader’s 4-digit return code.' })); return; }
    setActionLoadingId(id);
    try { await deliveryService.verifyReturnOtp(id, code); setOtpInputs((p) => ({ ...p, [id]: '' })); setSuccessNotice('Book received and returned to the library.'); await fetchData(); }
    catch (err: any) { setErrorMessages((p) => ({ ...p, [id]: err.response?.data?.detail || 'Return OTP verification failed.' })); }
    finally { setActionLoadingId(null); }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleAcceptTask = async (rentalId: string) => {
    setActionLoadingId(rentalId);
    setErrorMessages((prev) => ({ ...prev, [rentalId]: '' }));
    try {
      await deliveryService.acceptTask(rentalId);
      setSuccessNotice(`Order accepted! It is now out for delivery to reader.`);
      await fetchData();
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Failed to accept task.';
      setErrorMessages((prev) => ({ ...prev, [rentalId]: msg }));
    } finally {
      setActionLoadingId(null);
    }
  };

  const handleVerifyOtp = async (rentalId: string) => {
    const code = (otpInputs[rentalId] || '').trim();
    if (!code || code.length !== 4) {
      setErrorMessages((prev) => ({
        ...prev,
        [rentalId]: 'Please enter a valid 4-digit OTP provided by the reader.',
      }));
      return;
    }

    setActionLoadingId(rentalId);
    setErrorMessages((prev) => ({ ...prev, [rentalId]: '' }));
    try {
      await deliveryService.verifyOtp(rentalId, code);
      setSuccessNotice(`Doorstep OTP verified successfully! The rental loan is now active.`);
      // Clear OTP input
      setOtpInputs((prev) => {
        const next = { ...prev };
        delete next[rentalId];
        return next;
      });
      await fetchData();
    } catch (err: any) {
      const msg = err.response?.data?.detail || 'Invalid OTP code. Please verify with reader.';
      setErrorMessages((prev) => ({ ...prev, [rentalId]: msg }));
    } finally {
      setActionLoadingId(null);
    }
  };

  if (isLoading) {
    return (
      <div style={styles.loadingWrap}>
        <Loader2 size={36} className="animate-spin" color="#6542a6" />
        <p style={{ marginTop: '12px', color: '#6b7280', fontWeight: 500 }}>
          Loading delivery partner hub...
        </p>
      </div>
    );
  }

  const totalEarnings = activeRuns.reduce((sum, r) => sum + r.delivery_fee, 0);

  return (
    <div style={styles.container}>
      {/* Top Header */}
      <div style={styles.header}>
        <div style={styles.headerLeft}>
          <div style={styles.headerIcon}>
            <Truck size={28} color="#ffffff" />
          </div>
          <div>
            <h2 style={styles.title}>Delivery Partner Hub</h2>
            <p style={styles.subtitle}>
              Pick up packed book orders from local libraries and deliver them directly to readers.
            </p>
          </div>
        </div>
        <button onClick={() => { setSuccessNotice(null); void fetchData(); }} style={styles.refreshBtn}>
          <RefreshCw size={15} /> Refresh Tasks
        </button>
      </div>

      {/* Global Success Notification */}
      {successNotice && (
        <div style={styles.successBanner}>
          <CheckCircle2 size={18} color="#059669" />
          <span>{successNotice}</span>
        </div>
      )}

      {/* Overview Metric Cards */}
      <div style={styles.statsGrid}>
        <div style={styles.statCard}>
          <div style={styles.statIconWrapAmber}>
            <Clock size={20} color="#d97706" />
          </div>
          <div>
            <span style={styles.statLabel}>Available for Pickup</span>
            <div style={styles.statValue}>{availableTasks.length}</div>
          </div>
        </div>

        <div style={styles.statCard}>
          <div style={styles.statIconWrapBlue}>
            <Navigation size={20} color="#6542a6" />
          </div>
          <div>
            <span style={styles.statLabel}>Active Runs (In Transit)</span>
            <div style={styles.statValue}>{activeRuns.length}</div>
          </div>
        </div>

        <div style={styles.statCard}>
          <div style={styles.statIconWrapGreen}>
            <DollarSign size={20} color="#059669" />
          </div>
          <div>
            <span style={styles.statLabel}>Current Run Value</span>
            <div style={styles.statValue}>₹{totalEarnings}</div>
          </div>
        </div>
      </div>

      {/* SECTION 1: ACTIVE RUNS (OUT FOR DELIVERY) */}
      <div style={styles.section}>
        <div style={styles.sectionHeader}>
          <div style={styles.sectionTitleGroup}>
            <Navigation size={20} color="#6542a6" />
            <h3 style={styles.sectionTitle}>Active Runs (Doorstep Verification)</h3>
          </div>
          <span style={styles.activeBadge}>{activeRuns.length} In Transit</span>
        </div>

        {activeRuns.length === 0 ? (
          <div style={styles.emptyCard}>
            <CheckCircle2 size={40} color="#9ca3af" />
            <h4 style={styles.emptyTitle}>No deliveries in transit right now</h4>
            <p style={styles.emptySubtitle}>
              Accept any available order from a library below to begin your delivery run!
            </p>
          </div>
        ) : (
          <div style={styles.cardList}>
            {activeRuns.map((run) => (
              <div key={run.id} style={styles.activeRunCard}>
                <div style={styles.runCardHeader}>
                  <div>
                    <span style={styles.inTransitTag}>OUT FOR DELIVERY</span>
                    <h4 style={styles.bookTitle}>{run.book_title || 'Book Package'}</h4>
                    <p style={styles.bookAuthor}>by {run.book_author || 'Unknown'}</p>
                  </div>
                  <div style={styles.payoutBadge}>
                    <span style={styles.payoutLabel}>Payout</span>
                    <span style={styles.payoutAmount}>₹{run.delivery_fee}</span>
                  </div>
                </div>

                <div style={styles.routeBox}>
                  <div style={styles.routeStop}>
                    <Building2 size={16} color="#6b7280" />
                    <div>
                      <span style={styles.stopLabel}>Picked up from:</span>
                      <strong style={styles.stopText}>{run.library_name || 'Neighborhood Library'}</strong>
                    </div>
                  </div>

                  <div style={styles.routeDivider}>
                    <ArrowRight size={16} color="#9ca3af" />
                  </div>

                  <div style={styles.routeStop}>
                    <MapPin size={16} color="#ef4444" />
                    <div>
                      <span style={styles.stopLabel}>Deliver to Reader at:</span>
                      <strong style={styles.stopText}>{run.delivery_address}</strong>
                    </div>
                  </div>
                </div>

                {/* Doorstep OTP Verification Form */}
                <div style={styles.otpSection}>
                  <div style={styles.otpHeader}>
                    <KeyRound size={18} color="#b45309" />
                    <div>
                      <h5 style={styles.otpTitle}>Doorstep OTP Handover Verification</h5>
                      <p style={styles.otpHelp}>
                        Ask the reader for their 4-digit Delivery OTP shown on their screen to complete handover.
                      </p>
                    </div>
                  </div>

                  <div style={styles.otpInputRow}>
                    <input
                      type="text"
                      maxLength={4}
                      placeholder="4-digit OTP (e.g. 1234)"
                      value={otpInputs[run.id] || ''}
                      onChange={(e) => {
                        const val = e.target.value.replace(/\D/g, '');
                        setOtpInputs((prev) => ({ ...prev, [run.id]: val }));
                      }}
                      style={styles.otpInput}
                    />
                    <button
                      onClick={() => handleVerifyOtp(run.id)}
                      disabled={actionLoadingId === run.id || (otpInputs[run.id] || '').length !== 4}
                      style={{
                        ...styles.verifyOtpBtn,
                        opacity: (otpInputs[run.id] || '').length === 4 ? 1 : 0.6,
                      }}
                    >
                      {actionLoadingId === run.id ? (
                        <>
                          <Loader2 size={16} className="animate-spin" /> Verifying...
                        </>
                      ) : (
                        <>
                          <CheckCircle2 size={16} /> Verify OTP & Hand Over Book
                        </>
                      )}
                    </button>
                  </div>

                  {errorMessages[run.id] && (
                    <div style={styles.errorAlert}>
                      <AlertCircle size={16} color="#dc2626" />
                      <span>{errorMessages[run.id]}</span>
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* SECTION 2: AVAILABLE PICKUPS (WAITING AT LIBRARIES) */}
      <div style={styles.section}>
        <div style={styles.sectionHeader}><h3 style={styles.sectionTitle}>Book returns to collect</h3><span style={styles.activeBadge}>{returnTasks.length}</span></div>
        {returnTasks.length === 0 ? <p style={styles.emptySubtitle}>No return pickups are waiting.</p> : returnTasks.map((task) => <div key={task.rental_id} style={styles.activeRunCard}>
          <strong>{task.book_title}</strong><p>Collect from {task.delivery_address}; return to {task.library_name}</p>
          <button onClick={() => handleAcceptReturn(task.rental_id)} disabled={actionLoadingId === task.rental_id} style={styles.verifyOtpBtn}>Accept return pickup</button>
        </div>)}
        {activeReturns.map((run) => <div key={run.id} style={styles.activeRunCard}>
          <strong>{run.book_title} — Return in transit</strong><p>Deliver to {run.library_name}</p>
          <div style={styles.otpInputRow}><input type="text" inputMode="numeric" maxLength={4} placeholder="Reader return OTP" value={otpInputs[run.id] || ''}
            onChange={(e) => setOtpInputs((p) => ({ ...p, [run.id]: e.target.value.replace(/\D/g, '') }))} style={styles.otpInput} />
            <button onClick={() => handleVerifyReturn(run.id)} disabled={actionLoadingId === run.id || (otpInputs[run.id] || '').length !== 4} style={styles.verifyOtpBtn}>Verify return</button></div>
          {errorMessages[run.id] && <p style={{ color: '#b91c1c' }}>{errorMessages[run.id]}</p>}
        </div>)}
      </div>

      <div style={styles.section}>
        <div style={styles.sectionHeader}>
          <div style={styles.sectionTitleGroup}>
            <PackageCheck size={20} color="#16a34a" />
            <h3 style={styles.sectionTitle}>Available Library Pickups</h3>
          </div>
          <span style={styles.availableBadge}>{availableTasks.length} Ready</span>
        </div>

        {availableTasks.length === 0 ? (
          <div style={styles.emptyCard}>
            <PackageCheck size={40} color="#9ca3af" />
            <h4 style={styles.emptyTitle}>No packages waiting for pickup</h4>
            <p style={styles.emptySubtitle}>
              Libraries pack incoming book orders and confirm them here. Check back in a few minutes!
            </p>
          </div>
        ) : (
          <div style={styles.cardList}>
            {availableTasks.map((task) => (
              <div key={task.rental_id} style={styles.availableTaskCard}>
                <div style={styles.availableTopRow}>
                  <div>
                    <span style={styles.packedTag}>READY FOR PICKUP</span>
                    <h4 style={styles.bookTitle}>{task.book_title}</h4>
                    <p style={styles.bookAuthor}>by {task.book_author}</p>
                  </div>
                  <div style={styles.payoutBadge}>
                    <span style={styles.payoutLabel}>You Earn</span>
                    <span style={styles.payoutAmount}>₹{task.payout_amount}</span>
                  </div>
                </div>

                <div style={styles.routeBox}>
                  <div style={styles.routeStop}>
                    <Building2 size={16} color="#6542a6" />
                    <div>
                      <span style={styles.stopLabel}>Pickup Library:</span>
                      <strong style={styles.stopText}>{task.library_name}</strong>
                      <span style={styles.stopSubtext}>{task.library_address}</span>
                    </div>
                  </div>

                  <div style={styles.routeDivider}>
                    <ArrowRight size={16} color="#9ca3af" />
                  </div>

                  <div style={styles.routeStop}>
                    <MapPin size={16} color="#ef4444" />
                    <div>
                      <span style={styles.stopLabel}>Destination Address:</span>
                      <strong style={styles.stopText}>{task.delivery_address}</strong>
                      <span style={styles.stopSubtext}>Duration: {task.rental_days} Days Loan</span>
                    </div>
                  </div>
                </div>

                {errorMessages[task.rental_id] && (
                  <div style={styles.errorAlert}>
                    <AlertCircle size={16} color="#dc2626" />
                    <span>{errorMessages[task.rental_id]}</span>
                  </div>
                )}

                <div style={styles.taskFooter}>
                  <span style={styles.taskMetaTime}>
                    <Clock size={14} /> Packed on {new Date(task.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </span>
                  <button
                    onClick={() => handleAcceptTask(task.rental_id)}
                    disabled={actionLoadingId === task.rental_id}
                    style={styles.acceptBtn}
                  >
                    {actionLoadingId === task.rental_id ? (
                      <>
                        <Loader2 size={16} className="animate-spin" /> Accepting...
                      </>
                    ) : (
                      <>
                        <Truck size={16} /> Accept & Pick Up Order
                      </>
                    )}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  container: {
    maxWidth: '1000px',
    margin: '0 auto',
    padding: '24px 16px',
    fontFamily: 'inherit',
  },
  loadingWrap: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    justifyContent: 'center',
    padding: '80px 0',
  },
  header: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '24px',
    flexWrap: 'wrap',
    gap: '16px',
  },
  headerLeft: {
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
  },
  headerIcon: {
    width: '52px',
    height: '52px',
    borderRadius: '12px',
    backgroundColor: '#6542a6',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    boxShadow: '0 4px 12px rgba(37, 99, 235, 0.25)',
  },
  title: {
    fontSize: '24px',
    fontWeight: 700,
    color: '#111827',
    margin: 0,
  },
  subtitle: {
    fontSize: '14px',
    color: '#6b7280',
    marginTop: '4px',
    marginBottom: 0,
  },
  refreshBtn: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    padding: '8px 14px',
    borderRadius: '8px',
    border: '1px solid #d1d5db',
    backgroundColor: '#ffffff',
    color: '#374151',
    fontSize: '13px',
    fontWeight: 500,
    cursor: 'pointer',
  },
  successBanner: {
    display: 'flex',
    alignItems: 'center',
    gap: '10px',
    backgroundColor: '#ecfdf5',
    color: '#065f46',
    border: '1px solid #a7f3d0',
    padding: '12px 16px',
    borderRadius: '8px',
    fontSize: '14px',
    fontWeight: 500,
    marginBottom: '20px',
  },
  statsGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(min(220px, 100%), 1fr))',
    gap: '16px',
    marginBottom: '28px',
  },
  statCard: {
    backgroundColor: '#ffffff',
    borderRadius: '12px',
    padding: '16px 20px',
    border: '1px solid #e5e7eb',
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
    boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
  },
  statIconWrapAmber: {
    width: '44px',
    height: '44px',
    borderRadius: '10px',
    backgroundColor: '#fef3c7',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  statIconWrapBlue: {
    width: '44px',
    height: '44px',
    borderRadius: '10px',
    backgroundColor: '#d7e4d0',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  statIconWrapGreen: {
    width: '44px',
    height: '44px',
    borderRadius: '10px',
    backgroundColor: '#d1fae5',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  statLabel: {
    fontSize: '12px',
    fontWeight: 500,
    color: '#6b7280',
    textTransform: 'uppercase',
  },
  statValue: {
    fontSize: '22px',
    fontWeight: 700,
    color: '#111827',
    marginTop: '2px',
  },
  section: {
    marginBottom: '36px',
  },
  sectionHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '16px',
  },
  sectionTitleGroup: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
  },
  sectionTitle: {
    fontSize: '18px',
    fontWeight: 700,
    color: '#1f2937',
    margin: 0,
  },
  activeBadge: {
    backgroundColor: '#eae0fa',
    color: '#244c36',
    fontSize: '12px',
    fontWeight: 600,
    padding: '3px 10px',
    borderRadius: '12px',
    border: '1px solid #c7d9bf',
  },
  availableBadge: {
    backgroundColor: '#f0fdf4',
    color: '#15803d',
    fontSize: '12px',
    fontWeight: 600,
    padding: '3px 10px',
    borderRadius: '12px',
    border: '1px solid #bbf7d0',
  },
  emptyCard: {
    backgroundColor: '#ffffff',
    border: '1px dashed #d1d5db',
    borderRadius: '12px',
    padding: '36px 20px',
    textAlign: 'center',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: '8px',
  },
  emptyTitle: {
    fontSize: '15px',
    fontWeight: 600,
    color: '#374151',
    margin: 0,
  },
  emptySubtitle: {
    fontSize: '13px',
    color: '#6b7280',
    margin: 0,
  },
  cardList: {
    display: 'flex',
    flexDirection: 'column',
    gap: '16px',
  },
  activeRunCard: {
    backgroundColor: '#ffffff',
    border: '2px solid #7651a2',
    borderRadius: '12px',
    padding: '20px',
    boxShadow: '0 4px 12px rgba(59, 130, 246, 0.08)',
  },
  runCardHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: '16px',
  },
  inTransitTag: {
    backgroundColor: '#eae0fa',
    color: '#244c36',
    fontSize: '11px',
    fontWeight: 700,
    padding: '2px 8px',
    borderRadius: '4px',
    letterSpacing: '0.05em',
    display: 'inline-block',
    marginBottom: '6px',
  },
  packedTag: {
    backgroundColor: '#f0fdf4',
    color: '#166534',
    fontSize: '11px',
    fontWeight: 700,
    padding: '2px 8px',
    borderRadius: '4px',
    letterSpacing: '0.05em',
    display: 'inline-block',
    marginBottom: '6px',
  },
  bookTitle: {
    fontSize: '17px',
    fontWeight: 700,
    color: '#111827',
    margin: 0,
  },
  bookAuthor: {
    fontSize: '13px',
    color: '#6b7280',
    marginTop: '2px',
    margin: 0,
  },
  payoutBadge: {
    backgroundColor: '#f8fafc',
    border: '1px solid #e2e8f0',
    borderRadius: '8px',
    padding: '6px 12px',
    textAlign: 'right',
  },
  payoutLabel: {
    display: 'block',
    fontSize: '10px',
    color: '#64748b',
    textTransform: 'uppercase',
    fontWeight: 600,
  },
  payoutAmount: {
    display: 'block',
    fontSize: '18px',
    fontWeight: 700,
    color: '#059669',
  },
  routeBox: {
    backgroundColor: '#f9fafb',
    borderRadius: '8px',
    padding: '12px 16px',
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
    flexWrap: 'wrap',
    marginBottom: '16px',
  },
  routeStop: {
    display: 'flex',
    alignItems: 'flex-start',
    gap: '8px',
    flex: '1 1 200px',
  },
  routeDivider: {
    display: 'flex',
    alignItems: 'center',
  },
  stopLabel: {
    display: 'block',
    fontSize: '11px',
    color: '#6b7280',
  },
  stopText: {
    display: 'block',
    fontSize: '13px',
    color: '#111827',
  },
  stopSubtext: {
    display: 'block',
    fontSize: '12px',
    color: '#6b7280',
    marginTop: '2px',
  },
  otpSection: {
    backgroundColor: '#fffbeb',
    border: '1px solid #fef3c7',
    borderRadius: '8px',
    padding: '16px',
    marginTop: '12px',
  },
  otpHeader: {
    display: 'flex',
    alignItems: 'flex-start',
    gap: '10px',
    marginBottom: '12px',
  },
  otpTitle: {
    fontSize: '14px',
    fontWeight: 700,
    color: '#92400e',
    margin: 0,
  },
  otpHelp: {
    fontSize: '12px',
    color: '#b45309',
    marginTop: '2px',
    margin: 0,
  },
  otpInputRow: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    flexWrap: 'wrap',
  },
  otpInput: {
    padding: '10px 14px',
    fontSize: '16px',
    fontWeight: 700,
    letterSpacing: '0.2em',
    width: '180px',
    textAlign: 'center',
    borderRadius: '6px',
    border: '1px solid #d97706',
    backgroundColor: '#ffffff',
    color: '#111827',
    outline: 'none',
  },
  verifyOtpBtn: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    padding: '10px 18px',
    borderRadius: '6px',
    border: 'none',
    backgroundColor: '#059669',
    color: '#ffffff',
    fontSize: '14px',
    fontWeight: 600,
    cursor: 'pointer',
  },
  errorAlert: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    backgroundColor: '#fee2e2',
    color: '#dc2626',
    borderRadius: '6px',
    padding: '8px 12px',
    fontSize: '12px',
    marginTop: '10px',
  },
  availableTaskCard: {
    backgroundColor: '#ffffff',
    border: '1px solid #e5e7eb',
    borderRadius: '12px',
    padding: '20px',
    boxShadow: '0 1px 3px rgba(0,0,0,0.05)',
  },
  availableTopRow: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'flex-start',
    marginBottom: '16px',
  },
  taskFooter: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: '12px',
    marginTop: '12px',
    paddingTop: '12px',
    borderTop: '1px solid #f3f4f6',
  },
  taskMetaTime: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    fontSize: '12px',
    color: '#6b7280',
  },
  acceptBtn: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    padding: '10px 18px',
    borderRadius: '8px',
    border: 'none',
    backgroundColor: '#6542a6',
    color: '#ffffff',
    fontSize: '14px',
    fontWeight: 600,
    cursor: 'pointer',
  },
};
