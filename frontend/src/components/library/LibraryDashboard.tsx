import React, { useState, useEffect } from 'react';
import { libraryService } from '../../services/libraryService';
import { rentalService } from '../../services/rentalService';
import {
  Library,
  InventoryItem,
  LibraryCreateData,
  AddBookInventoryData,
} from '../../types/library';
import { RentalOrder } from '../../types/rental';
import { RegisterLibraryModal } from './RegisterLibraryModal';
import { AddBookModal } from './AddBookModal';
import { InventoryEditor } from './InventoryEditor';
import { LibraryEditor } from './LibraryEditor';
import {
  Building2,
  BookOpen,
  Plus,
  MapPin,
  Phone,
  CheckCircle,
  Package,
  Layers,
  Sparkles,
  Loader2,
  Inbox,
  Check,
} from 'lucide-react';

export const LibraryDashboard: React.FC = () => {
  const [library, setLibrary] = useState<Library | null>(null);
  const [inventory, setInventory] = useState<InventoryItem[]>([]);
  const [orders, setOrders] = useState<RentalOrder[]>([]);
  const [activeTab, setActiveTab] = useState<'inventory' | 'orders'>('inventory');
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [isAddBookOpen, setIsAddBookOpen] = useState<boolean>(false);
  const [confirmingId, setConfirmingId] = useState<string | null>(null);
  const [damageFees, setDamageFees] = useState<Record<string, string>>({});
  const [inspectionId, setInspectionId] = useState<string | null>(null);
  const [editingInventory, setEditingInventory] = useState<InventoryItem | null>(null);
  const [editingLibrary, setEditingLibrary] = useState(false);

  const fetchLibraryData = async () => {
    setIsLoading(true);
    try {
      const lib = await libraryService.getMyLibrary();
      setLibrary(lib);
      if (lib) {
        const [inv, ords] = await Promise.all([
          libraryService.getMyInventory(),
          rentalService.getLibraryOrders(),
        ]);
        setInventory(inv);
        setOrders(ords);
      }
    } catch (err) {
      console.error('Failed to fetch library data:', err);
    } finally {
      setIsLoading(false);
    }
  };

  const handleCompleteReturn = async (orderId: string) => {
    setInspectionId(orderId);
    try {
      await rentalService.completeReturn(orderId, Number(damageFees[orderId] || 0));
      setOrders(await rentalService.getLibraryOrders());
      setInventory(await libraryService.getMyInventory());
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to complete book inspection.');
    } finally { setInspectionId(null); }
  };

  useEffect(() => {
    fetchLibraryData();
  }, []);

  const handleRegisterLibrary = async (data: LibraryCreateData) => {
    const newLib = await libraryService.registerLibrary(data);
    setLibrary(newLib);
    setInventory([]);
    setOrders([]);
  };

  const handleAddBook = async (data: AddBookInventoryData) => {
    await libraryService.addBookAndStock(data);
    const updatedInv = await libraryService.getMyInventory();
    setInventory(updatedInv);
  };

  const handleConfirmOrder = async (orderId: string) => {
    setConfirmingId(orderId);
    try {
      await rentalService.confirmOrder(orderId);
      const updatedOrders = await rentalService.getLibraryOrders();
      setOrders(updatedOrders);
    } catch (err: any) {
      alert(err.response?.data?.detail || 'Failed to confirm order.');
    } finally {
      setConfirmingId(null);
    }
  };

  if (isLoading) {
    return (
      <div style={styles.loadingContainer}>
        <Loader2 size={32} className="animate-spin" color="#6542a6" />
        <p style={{ marginTop: '12px', color: '#6b7280' }}>Loading your library dashboard...</p>
      </div>
    );
  }

  if (!library) {
    return <RegisterLibraryModal onSuccess={handleRegisterLibrary} />;
  }

  const totalTitles = inventory.length;
  const totalPhysicalCopies = inventory.reduce((acc, item) => acc + item.total_copies, 0);
  const totalAvailableCopies = inventory.reduce((acc, item) => acc + item.available_copies, 0);
  const pendingOrdersCount = orders.filter((o) => o.status === 'requested').length;

  return (
    <div style={styles.container}>
      {/* Library Banner Header */}
      <div style={styles.banner}>
        <div style={styles.bannerLeft}>
          <div style={styles.libraryIconCircle}>
            <Building2 size={32} color="#31563e" />
          </div>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
              <h2 style={styles.libraryName}>{library.name}</h2>
              <span style={{ ...styles.approvedBadge, backgroundColor: library.status === 'approved' ? '#ecfdf5' : library.status === 'pending' ? '#fffbeb' : '#fef2f2', color: library.status === 'approved' ? '#065f46' : library.status === 'pending' ? '#92400e' : '#991b1b', borderColor: library.status === 'approved' ? '#a7f3d0' : library.status === 'pending' ? '#fde68a' : '#fecaca' }}>
                <CheckCircle size={14} /> {library.status === 'approved' ? 'Approved & Active' : library.status === 'pending' ? 'Pending admin review' : 'Suspended'}
              </span>
            </div>
            <div style={styles.metaRow}>
              <span style={styles.metaItem}>
                <MapPin size={15} color="#6b7280" /> {library.address}
              </span>
              {library.phone && (
                <span style={styles.metaItem}>
                  <Phone size={15} color="#6b7280" /> {library.phone}
                </span>
              )}
              <span style={styles.metaItem}>
                GPS: {library.latitude.toFixed(4)}, {library.longitude.toFixed(4)}
              </span>
            </div>
          </div>
        </div>

        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
          <button onClick={() => setEditingLibrary(true)} style={styles.addBookBtn}>Edit library</button>
          <button onClick={() => setIsAddBookOpen(true)} style={styles.addBookBtn}>
            <Plus size={18} /> Stock New Book
          </button>
        </div>
      </div>

      {editingLibrary && <LibraryEditor library={library} onCancel={() => setEditingLibrary(false)}
        onSaved={updated => { setLibrary(updated); setEditingLibrary(false); }} />}

      {/* Metrics Row */}
      <div style={styles.metricsGrid}>
        <div style={styles.metricCard}>
          <div style={styles.metricIconWrap}>
            <BookOpen size={22} color="#6542a6" />
          </div>
          <div>
            <div style={styles.metricVal}>{totalTitles}</div>
            <div style={styles.metricLabel}>Book Titles Stocked</div>
          </div>
        </div>

        <div style={styles.metricCard}>
          <div style={{ ...styles.metricIconWrap, backgroundColor: '#fef3c7' }}>
            <Layers size={22} color="#b45309" />
          </div>
          <div>
            <div style={styles.metricVal}>{totalPhysicalCopies}</div>
            <div style={styles.metricLabel}>Physical Copies</div>
          </div>
        </div>

        <div style={styles.metricCard}>
          <div style={{ ...styles.metricIconWrap, backgroundColor: '#ecfdf5' }}>
            <Package size={22} color="#059669" />
          </div>
          <div>
            <div style={styles.metricVal}>{totalAvailableCopies}</div>
            <div style={styles.metricLabel}>Available to Rent</div>
          </div>
        </div>

        <div
          onClick={() => setActiveTab('orders')}
          style={{
            ...styles.metricCard,
            borderColor: pendingOrdersCount > 0 ? '#f59e0b' : '#e5e7eb',
            cursor: 'pointer',
          }}
        >
          <div style={{ ...styles.metricIconWrap, backgroundColor: '#ffedd5' }}>
            <Inbox size={22} color="#ea580c" />
          </div>
          <div>
            <div style={{ ...styles.metricVal, color: pendingOrdersCount > 0 ? '#ea580c' : '#111827' }}>
              {pendingOrdersCount}
            </div>
            <div style={styles.metricLabel}>Orders Awaiting Packing</div>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div style={styles.tabsRow}>
        <button
          onClick={() => setActiveTab('inventory')}
          style={{
            ...styles.tabBtn,
            borderBottomColor: activeTab === 'inventory' ? '#6542a6' : 'transparent',
            color: activeTab === 'inventory' ? '#244c36' : '#6b7280',
          }}
        >
          <BookOpen size={16} /> Shelves & Inventory ({inventory.length})
        </button>

        <button
          onClick={() => setActiveTab('orders')}
          style={{
            ...styles.tabBtn,
            borderBottomColor: activeTab === 'orders' ? '#6542a6' : 'transparent',
            color: activeTab === 'orders' ? '#244c36' : '#6b7280',
          }}
        >
          <Inbox size={16} /> Rental Orders ({orders.length})
          {pendingOrdersCount > 0 && (
            <span style={styles.pillBadge}>{pendingOrdersCount} new</span>
          )}
        </button>
      </div>

      {/* Tab 1: Inventory Shelf */}
      {activeTab === 'inventory' && (
        <div>
          {editingInventory && <InventoryEditor item={editingInventory} onCancel={() => setEditingInventory(null)}
            onSaved={updated => {
              setInventory(items => items.map(item => item.id === updated.id ? updated : item));
              setEditingInventory(null);
            }} />}
          {inventory.length === 0 ? (
            <div style={styles.emptyState}>
              <Sparkles size={40} color="#9ca3af" />
              <h4 style={styles.emptyTitle}>Your library has no books stocked yet</h4>
              <p style={styles.emptyText}>
                Click the "Stock New Book" button above to add books to your shelves with daily rates.
              </p>
              <button onClick={() => setIsAddBookOpen(true)} style={styles.emptyBtn}>
                <Plus size={16} /> Add Your First Book
              </button>
            </div>
          ) : (
            <div style={styles.tableCard}>
              <table style={styles.table}>
                <thead>
                  <tr style={styles.thRow}>
                    <th style={styles.th}>Book Title & Author</th>
                    <th style={styles.th}>ISBN / Genre</th>
                    <th style={styles.th}>Condition</th>
                    <th style={styles.th}>Copies (Avail/Total)</th>
                    <th style={styles.th}>Daily Rent</th>
                    <th style={styles.th}>Deposit</th>
                    <th style={styles.th}>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {inventory.map((item) => (
                    <tr key={item.id} style={styles.tr}>
                      <td style={styles.td}>
                        <div style={styles.bookTitle}>{item.book.title}</div>
                        <div style={styles.bookAuthor}>by {item.book.author}</div>
                      </td>
                      <td style={styles.td}>
                        <div style={styles.isbn}>{item.book.isbn}</div>
                        <div style={styles.genre}>{item.book.genre || 'General'}</div>
                      </td>
                      <td style={styles.td}>
                        <span
                          style={{
                            ...styles.condBadge,
                            backgroundColor:
                              item.condition === 'new'
                                ? '#ecfdf5'
                                : item.condition === 'good'
                                ? '#eae0fa'
                                : '#fef3c7',
                            color:
                              item.condition === 'new'
                                ? '#065f46'
                                : item.condition === 'good'
                                ? '#31563e'
                                : '#92400e',
                          }}
                        >
                          {item.condition.toUpperCase()}
                        </span>
                      </td>
                      <td style={styles.td}>
                        <span style={styles.copiesText}>
                          <strong style={{ color: item.available_copies > 0 ? '#059669' : '#dc2626' }}>
                            {item.available_copies}
                          </strong>{' '}
                          / {item.total_copies}
                        </span>
                      </td>
                      <td style={styles.td}>
                        <span style={styles.price}>₹{item.rental_price_per_day.toFixed(2)}/day</span>
                      </td>
                      <td style={styles.td}>
                        <span style={styles.deposit}>₹{item.security_deposit.toFixed(2)}</span>
                      </td>
                      <td style={styles.td}><button onClick={() => setEditingInventory(item)}>Edit stock</button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Incoming Rental Orders */}
      {activeTab === 'orders' && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
          {orders.length === 0 ? (
            <div style={styles.emptyState}>
              <Inbox size={40} color="#9ca3af" />
              <h4 style={styles.emptyTitle}>No rental requests yet</h4>
              <p style={styles.emptyText}>
                When nearby readers rent books from your library, their orders will appear here.
              </p>
            </div>
          ) : (
            orders.map((ord) => (
              <div key={ord.id} style={styles.orderCard}>
                <div style={styles.orderCardLeft}>
                  <div style={styles.orderBookTitle}>{ord.book_title || 'Book Loan'}</div>
                  <div style={styles.orderMeta}>
                    Duration: <strong>{ord.rental_days} Days</strong> • Total Paid by Reader: <strong>₹{ord.total_paid.toFixed(2)}</strong> (Includes ₹{ord.security_deposit.toFixed(2)} deposit)
                  </div>
                  <div style={styles.orderAddress}>
                    📍 Delivery Address: <span>{ord.delivery_address}</span>
                  </div>
                </div>

                <div style={styles.orderCardRight}>
                  <span
                    style={{
                      ...styles.statusBadge,
                      backgroundColor: ord.status === 'requested' ? '#fef3c7' : '#dcfce7',
                      color: ord.status === 'requested' ? '#92400e' : '#166534',
                    }}
                  >
                    {ord.status === 'requested' ? '⏳ Awaiting Packing' : `Status: ${ord.status.toUpperCase()}`}
                  </span>

                  {ord.status === 'requested' && (
                    <button
                      onClick={() => handleConfirmOrder(ord.id)}
                      disabled={confirmingId === ord.id}
                      style={styles.confirmBtn}
                    >
                      {confirmingId === ord.id ? (
                        <Loader2 size={15} className="animate-spin" />
                      ) : (
                        <Check size={15} />
                      )}
                      Confirm & Pack Book
                    </button>
                  )}
                  {ord.status === 'returned' && <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                    <label>Damage charge ₹<input aria-label="Damage charge" type="number" min="0" max={ord.security_deposit} step="0.01"
                      value={damageFees[ord.id] ?? '0'} onChange={(e) => setDamageFees((p) => ({ ...p, [ord.id]: e.target.value }))} /></label>
                    <button onClick={() => handleCompleteReturn(ord.id)} disabled={inspectionId === ord.id} style={styles.confirmBtn}>
                      {inspectionId === ord.id ? 'Saving…' : `Inspect & record refund`}
                    </button>
                  </div>}
                  {ord.status === 'completed' && <span>Refund recorded: ₹{ord.refund_amount.toFixed(2)}
                    {ord.transactions?.some(t => t.type === 'deposit_refund' && t.status === 'pending') && ' · Pending manual test processing'}</span>}
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {/* Add Book Modal */}
      <AddBookModal
        isOpen={isAddBookOpen}
        onClose={() => setIsAddBookOpen(false)}
        onSuccess={handleAddBook}
      />
    </div>
  );
};

const styles: { [key: string]: React.CSSProperties } = {
  container: {
    display: 'flex',
    flexDirection: 'column',
    gap: '24px',
  },
  loadingContainer: {
    padding: '60px 0',
    textAlign: 'center',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
  },
  banner: {
    backgroundColor: '#ffffff',
    border: '1px solid #e5e7eb',
    borderRadius: '12px',
    padding: '24px',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: '16px',
    boxShadow: '0 1px 3px 0 rgba(0, 0, 0, 0.05)',
  },
  bannerLeft: {
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
  },
  libraryIconCircle: {
    width: '56px',
    height: '56px',
    backgroundColor: '#eae0fa',
    borderRadius: '12px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  libraryName: {
    fontSize: '1.4rem',
    fontWeight: 800,
    color: '#111827',
    margin: 0,
  },
  approvedBadge: {
    display: 'inline-flex',
    alignItems: 'center',
    gap: '4px',
    padding: '4px 8px',
    backgroundColor: '#ecfdf5',
    color: '#065f46',
    borderRadius: '9999px',
    fontSize: '0.75rem',
    fontWeight: 600,
  },
  metaRow: {
    display: 'flex',
    alignItems: 'center',
    gap: '14px',
    marginTop: '6px',
    flexWrap: 'wrap',
  },
  metaItem: {
    display: 'flex',
    alignItems: 'center',
    gap: '4px',
    fontSize: '0.85rem',
    color: '#6b7280',
  },
  addBookBtn: {
    display: 'inline-flex',
    alignItems: 'center',
    gap: '6px',
    backgroundColor: '#6542a6',
    color: '#ffffff',
    padding: '10px 18px',
    borderRadius: '8px',
    fontWeight: 600,
    fontSize: '0.9rem',
    border: 'none',
    cursor: 'pointer',
  },
  metricsGrid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fit, minmax(min(200px, 100%), 1fr))',
    gap: '16px',
  },
  metricCard: {
    backgroundColor: '#ffffff',
    border: '1px solid #e5e7eb',
    borderRadius: '10px',
    padding: '16px 20px',
    display: 'flex',
    alignItems: 'center',
    gap: '16px',
  },
  metricIconWrap: {
    width: '44px',
    height: '44px',
    borderRadius: '10px',
    backgroundColor: '#eae0fa',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  metricVal: {
    fontSize: '1.5rem',
    fontWeight: 800,
    color: '#111827',
    lineHeight: 1.1,
  },
  metricLabel: {
    fontSize: '0.8rem',
    color: '#6b7280',
    marginTop: '2px',
  },
  tabsRow: {
    display: 'flex',
    gap: '24px',
    borderBottom: '2px solid #e5e7eb',
  },
  tabBtn: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    padding: '10px 4px',
    background: 'none',
    border: 'none',
    borderBottom: '3px solid transparent',
    fontSize: '0.95rem',
    fontWeight: 700,
    cursor: 'pointer',
    marginBottom: '-2px',
  },
  pillBadge: {
    backgroundColor: '#ea580c',
    color: '#ffffff',
    padding: '2px 8px',
    borderRadius: '9999px',
    fontSize: '0.72rem',
    fontWeight: 700,
  },
  emptyState: {
    backgroundColor: '#ffffff',
    border: '2px dashed #e5e7eb',
    borderRadius: '12px',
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
    maxWidth: '440px',
    margin: '8px auto 20px auto',
  },
  emptyBtn: {
    display: 'inline-flex',
    alignItems: 'center',
    gap: '6px',
    padding: '9px 16px',
    backgroundColor: '#6542a6',
    color: '#ffffff',
    borderRadius: '6px',
    fontWeight: 600,
    border: 'none',
    cursor: 'pointer',
  },
  tableCard: {
    backgroundColor: '#ffffff',
    border: '1px solid #e5e7eb',
    borderRadius: '10px',
    overflow: 'hidden',
  },
  table: {
    width: '100%',
    borderCollapse: 'collapse',
    textAlign: 'left',
  },
  thRow: {
    backgroundColor: '#f9fafb',
    borderBottom: '1px solid #e5e7eb',
  },
  th: {
    padding: '12px 16px',
    fontSize: '0.8rem',
    fontWeight: 600,
    color: '#4b5563',
    textTransform: 'uppercase',
  },
  tr: {
    borderBottom: '1px solid #f3f4f6',
  },
  td: {
    padding: '14px 16px',
    fontSize: '0.9rem',
  },
  bookTitle: {
    fontWeight: 700,
    color: '#111827',
  },
  bookAuthor: {
    fontSize: '0.8rem',
    color: '#6b7280',
  },
  isbn: {
    fontFamily: 'monospace',
    fontSize: '0.85rem',
  },
  genre: {
    fontSize: '0.75rem',
    color: '#9ca3af',
  },
  condBadge: {
    display: 'inline-block',
    padding: '3px 8px',
    borderRadius: '6px',
    fontSize: '0.75rem',
    fontWeight: 700,
  },
  copiesText: {
    fontSize: '0.9rem',
  },
  price: {
    fontWeight: 700,
    color: '#15803d',
  },
  deposit: {
    color: '#4b5563',
  },
  orderCard: {
    backgroundColor: '#ffffff',
    border: '1px solid #e5e7eb',
    borderRadius: '10px',
    padding: '18px 20px',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: '14px',
  },
  orderCardLeft: {
    display: 'flex',
    flexDirection: 'column',
    gap: '4px',
  },
  orderBookTitle: {
    fontSize: '1.05rem',
    fontWeight: 800,
    color: '#111827',
  },
  orderMeta: {
    fontSize: '0.85rem',
    color: '#4b5563',
  },
  orderAddress: {
    fontSize: '0.8rem',
    color: '#6b7280',
  },
  orderCardRight: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'flex-end',
    gap: '8px',
  },
  statusBadge: {
    padding: '4px 10px',
    borderRadius: '9999px',
    fontSize: '0.75rem',
    fontWeight: 700,
  },
  confirmBtn: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    padding: '8px 14px',
    backgroundColor: '#16a34a',
    color: '#ffffff',
    border: 'none',
    borderRadius: '6px',
    fontWeight: 600,
    fontSize: '0.85rem',
    cursor: 'pointer',
  },
};
