import React, { useState, useEffect, useRef } from 'react';
import { bookService, BookDiscoveryItem, NearbyStockInfo } from '../../services/bookService';
import { BookDiscoveryCard } from './BookDiscoveryCard';
import { RentalCheckoutModal } from '../rental/RentalCheckoutModal';
import { RentalOrder } from '../../types/rental';
import { useAuth } from '../../context/AuthContext';
import type { useSavedBooks } from '../../hooks/useSavedBooks';
import { Search, MapPin, SlidersHorizontal, Loader2, BookOpen, X } from 'lucide-react';

interface ReaderDiscoveryViewProps {
  savedBooks: ReturnType<typeof useSavedBooks>;
  onRentSuccess?: (order: RentalOrder) => void;
  onRequireAuth?: () => void;
}

export const ReaderDiscoveryView: React.FC<ReaderDiscoveryViewProps> = ({
  savedBooks,
  onRentSuccess,
  onRequireAuth,
}) => {
  const { user, isAuthenticated } = useAuth();
  const [books, setBooks] = useState<BookDiscoveryItem[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [searchError, setSearchError] = useState(false);
  const [locationMessage, setLocationMessage] = useState('');
  const [checkoutMessage, setCheckoutMessage] = useState('');
  const requestId = useRef(0);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [radiusKm, setRadiusKm] = useState<number>(10);
  const [sort, setSort] = useState<'distance' | 'price' | 'title'>('distance');
  const [latitude, setLatitude] = useState<number>(user?.latitude ?? 28.6139);
  const [longitude, setLongitude] = useState<number>(user?.longitude ?? 77.2090);

  // Modals state
  const [previewBook, setPreviewBook] = useState<BookDiscoveryItem | null>(null);
  const [checkoutTarget, setCheckoutTarget] = useState<{
    bookItem: BookDiscoveryItem;
    stockInfo: NearbyStockInfo;
  } | null>(null);

  const fetchNearbyBooks = async () => {
    const currentRequest = ++requestId.current;
    setIsLoading(true);
    setSearchError(false);
    try {
      const data = await bookService.discoverNearby(
        latitude,
        longitude,
        radiusKm,
        searchQuery || undefined,
        true,
        sort
      );
      if (currentRequest === requestId.current) setBooks(data);
    } catch {
      if (currentRequest === requestId.current) setSearchError(true);
    } finally {
      if (currentRequest === requestId.current) setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchNearbyBooks();
    return () => { requestId.current++; };
  }, [radiusKm, latitude, longitude, sort]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    fetchNearbyBooks();
  };

  const handleDetectGPS = () => {
    setLocationMessage('Finding your location…');
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          setLatitude(pos.coords.latitude);
          setLongitude(pos.coords.longitude);
          setLocationMessage('Location updated.');
        },
        () => {
          setLocationMessage('Location unavailable. Your current search area is unchanged.');
        }
      );
    } else setLocationMessage('Location is not supported in this browser.');
  };

  const handleStartCheckout = (bookItem: BookDiscoveryItem, stockInfo: NearbyStockInfo) => {
    if (!isAuthenticated) {
      if (onRequireAuth) onRequireAuth();
      return;
    }
    if (user?.role !== 'reader') {
      setPreviewBook(null);
      setCheckoutMessage('Only reader accounts can place rental orders.');
      return;
    }
    setPreviewBook(null);
    setCheckoutTarget({ bookItem, stockInfo });
  };

  return (
    <div style={styles.container}>
      {/* Search & Location Filter Bar */}
      <div className="discovery-filters">
        <form onSubmit={handleSearchSubmit} style={styles.searchRow}>
          <div style={styles.searchInputWrap}>
            <Search size={18} color="#9ca3af" />
            <input
              type="search"
              maxLength={100}
              aria-label="Search titles, authors or genres"
              placeholder="Search titles, authors or genres"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              style={styles.searchInput}
            />
          </div>
          <button type="submit" style={styles.searchBtn}>
            Search
          </button>
        </form>

        <div style={styles.filterControls}>
          <div className="radius-group" style={styles.radiusGroup}>
            <span style={styles.filterLabel}>
              <SlidersHorizontal size={14} /> Distance Radius:
            </span>
            {[5, 10, 25, 50].map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => setRadiusKm(r)}
                style={{
                  ...styles.radiusPill,
                  backgroundColor: radiusKm === r ? '#6542a6' : '#f3eff9',
                  color: radiusKm === r ? '#ffffff' : '#4b5563',
                  fontWeight: radiusKm === r ? 700 : 500,
                }}
              >
                {r} km
              </button>
            ))}
          </div>

          <button type="button" onClick={handleDetectGPS} style={styles.gpsBtn}>
            <MapPin size={14} />
            <span>GPS: {latitude.toFixed(2)}°, {longitude.toFixed(2)}° (Update)</span>
          </button>
        </div>
        {locationMessage && <p className="location-message" role="status">{locationMessage}</p>}
      </div>
      {savedBooks.error && <p role="alert" className="location-message">{savedBooks.error}</p>}
      {checkoutMessage && <div className="location-message" role="status">
        {checkoutMessage} <button onClick={() => setCheckoutMessage('')}>Dismiss</button>
      </div>}

      {/* Results Header */}
      <div style={styles.resultsHeader}>
        <h2 className="results-title">
          Available in Nearby Libraries ({books.length} {books.length === 1 ? 'book' : 'books'})
        </h2>
        <div className="results-options">
          <span style={styles.radiusNotice}>Within {radiusKm} km of your location</span>
          <label>Sort by
            <select value={sort} onChange={e => setSort(e.target.value as typeof sort)}>
              <option value="distance">Nearest</option>
              <option value="price">Lowest price</option>
              <option value="title">Title</option>
            </select>
          </label>
        </div>
      </div>

      {/* Grid or Empty State */}
      {isLoading ? (
        <div style={styles.loadingWrap}>
          <Loader2 size={32} className="animate-spin" color="#6542a6" />
          <p style={{ marginTop: '12px', color: '#6b7280' }}>Finding books in nearby libraries...</p>
        </div>
      ) : searchError ? (
        <div className="empty-library" role="alert">
          <h3>Couldn’t load nearby books</h3>
          <p>Check your connection and try again.</p>
          <button onClick={fetchNearbyBooks}>Try again</button>
        </div>
      ) : books.length === 0 ? (
        <div className="empty-library">
          <span className="empty-library-icon"><BookOpen size={27} /></span>
          <h3>No books found within {radiusKm} km</h3>
          <p>Try a wider radius or clear your search to discover more books.</p>
          <button onClick={() => setRadiusKm(radiusKm === 50 ? 10 : 50)}>
            {radiusKm === 50 ? 'Reset radius to 10 km' : 'Expand Radius to 50 km'}
          </button>
        </div>
      ) : (
        <div className="book-grid">
          {books.map((item) => (
            <BookDiscoveryCard
              key={item.book.id}
              item={item}
              canSave={user?.role === 'reader'}
              saved={savedBooks.books.some(book => book.id === item.book.id)}
              saving={savedBooks.pending.includes(item.book.id) || savedBooks.loading}
              onSave={() => void savedBooks.toggle(item.book)}
              onSelect={(selected) => {
                setPreviewBook(selected);
              }}
            />
          ))}
        </div>
      )}

      {/* Library Selection Preview Modal */}
      {previewBook && (
        <div style={styles.modalOverlay}>
          <div className="modal-surface" style={styles.modal}>
            <div style={styles.modalHeader}>
              <h3 style={styles.modalTitle}>Rent "{previewBook.book.title}"</h3>
              <button onClick={() => setPreviewBook(null)} style={styles.closeBtn}>
                <X size={20} />
              </button>
            </div>

            <p style={styles.modalSubtitle}>
              by {previewBook.book.author} • ISBN: {previewBook.book.isbn}
            </p>

            <div style={styles.stockedLibsHeading}>Libraries Stocking This Book:</div>
            <div style={styles.libList}>
              {previewBook.nearby_libraries.map((lib) => (
                <div key={lib.inventory_id} style={styles.libCard}>
                  <div>
                    <div style={styles.libCardName}>🏛️ {lib.library_name}</div>
                    <div style={styles.libCardDist}>
                      📍 {lib.distance_km.toFixed(1)} km away • {lib.library_address}
                    </div>
                    <div style={styles.libCardStock}>
                      Condition: <strong>{lib.condition.toUpperCase()}</strong> • Available: <strong>{lib.available_copies} copies</strong>
                    </div>
                  </div>
                  <div style={styles.libCardRight}>
                    <div style={styles.libCardPrice}>₹{lib.rental_price_per_day.toFixed(2)}/day</div>
                    <div style={styles.libCardDeposit}>Deposit: ₹{lib.security_deposit.toFixed(2)}</div>
                    <button
                      onClick={() => handleStartCheckout(previewBook, lib)}
                      style={styles.chooseLibBtn}
                    >
                      Select & Rent
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Checkout Modal */}
      {checkoutTarget && (
        <RentalCheckoutModal
          isOpen={!!checkoutTarget}
          onClose={() => setCheckoutTarget(null)}
          book={checkoutTarget.bookItem.book}
          stockInfo={checkoutTarget.stockInfo}
          defaultAddress={user?.address || ''}
          onOrderSuccess={(order) => {
            fetchNearbyBooks(); // Refresh available counts
            if (onRentSuccess) onRentSuccess(order);
          }}
        />
      )}
    </div>
  );
};

const styles: { [key: string]: React.CSSProperties } = {
  container: {
    display: 'flex',
    flexDirection: 'column',
    gap: '24px',
  },
  filterCard: {
    backgroundColor: '#ffffff',
    borderRadius: '12px',
    border: '1px solid #e5e7eb',
    padding: '20px',
    boxShadow: '0 1px 3px rgba(0, 0, 0, 0.05)',
    display: 'flex',
    flexDirection: 'column',
    gap: '16px',
  },
  searchRow: {
    display: 'flex',
    gap: '12px',
  },
  searchInputWrap: {
    flex: 1,
    display: 'flex',
    alignItems: 'center',
    gap: '10px',
    backgroundColor: '#f9fafb',
    border: '1px solid #d1d5db',
    borderRadius: '8px',
    padding: '10px 14px',
  },
  searchInput: {
    border: 'none',
    backgroundColor: 'transparent',
    outline: 'none',
    width: '100%',
    fontSize: '0.95rem',
  },
  searchBtn: {
    padding: '10px 20px',
    backgroundColor: '#6542a6',
    color: '#ffffff',
    border: 'none',
    borderRadius: '8px',
    fontWeight: 600,
    fontSize: '0.95rem',
    cursor: 'pointer',
  },
  filterControls: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: '12px',
  },
  radiusGroup: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    flexWrap: 'wrap',
  },
  filterLabel: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    fontSize: '0.85rem',
    fontWeight: 600,
    color: '#4b5563',
  },
  radiusPill: {
    padding: '6px 12px',
    borderRadius: '9999px',
    border: '1px solid #e5e7eb',
    fontSize: '0.8rem',
    cursor: 'pointer',
  },
  gpsBtn: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    padding: '6px 12px',
    backgroundColor: '#f0e8fc',
    border: '1px solid #d9c8ef',
    borderRadius: '8px',
    color: '#563783',
    fontSize: '0.8rem',
    fontWeight: 600,
    cursor: 'pointer',
  },
  resultsHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    flexWrap: 'wrap',
    gap: '8px',
  },
  resultsTitle: {
    fontSize: '1.25rem',
    fontWeight: 800,
    color: '#111827',
    margin: 0,
  },
  radiusNotice: {
    fontSize: '0.85rem',
    color: '#6b7280',
    fontWeight: 500,
  },
  loadingWrap: {
    padding: '60px 0',
    textAlign: 'center',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
  },
  emptyWrap: {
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
    margin: '8px auto 16px auto',
  },
  expandRadiusBtn: {
    padding: '8px 16px',
    backgroundColor: '#6542a6',
    color: '#ffffff',
    borderRadius: '6px',
    border: 'none',
    fontWeight: 600,
    cursor: 'pointer',
  },
  grid: {
    display: 'grid',
    gridTemplateColumns: 'repeat(auto-fill, minmax(240px, 1fr))',
    gap: '20px',
  },
  modalOverlay: {
    position: 'fixed',
    top: 0,
    left: 0,
    right: 0,
    bottom: 0,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    zIndex: 1000,
    padding: '16px',
  },
  modal: {
    backgroundColor: '#ffffff',
    borderRadius: '12px',
    maxWidth: '560px',
    width: '100%',
    maxHeight: '90vh',
    overflowY: 'auto',
    padding: '24px',
    boxShadow: '0 20px 25px -5px rgba(0, 0, 0, 0.1)',
  },
  modalHeader: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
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
  modalSubtitle: {
    fontSize: '0.85rem',
    color: '#6b7280',
    marginTop: '4px',
    marginBottom: '16px',
    paddingBottom: '12px',
    borderBottom: '1px solid #e5e7eb',
  },
  stockedLibsHeading: {
    fontSize: '0.9rem',
    fontWeight: 700,
    color: '#374151',
    marginBottom: '10px',
  },
  libList: {
    display: 'flex',
    flexDirection: 'column',
    gap: '12px',
  },
  libCard: {
    border: '1px solid #e5e7eb',
    borderRadius: '8px',
    padding: '14px',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: '#f9fafb',
  },
  libCardName: {
    fontWeight: 700,
    color: '#111827',
    fontSize: '0.95rem',
  },
  libCardDist: {
    fontSize: '0.8rem',
    color: '#6b7280',
    marginTop: '2px',
  },
  libCardStock: {
    fontSize: '0.78rem',
    color: '#059669',
    marginTop: '4px',
  },
  libCardRight: {
    textAlign: 'right',
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'flex-end',
    gap: '4px',
  },
  libCardPrice: {
    fontWeight: 800,
    color: '#15803d',
    fontSize: '0.95rem',
  },
  libCardDeposit: {
    fontSize: '0.75rem',
    color: '#6b7280',
  },
  chooseLibBtn: {
    marginTop: '6px',
    padding: '6px 12px',
    backgroundColor: '#6542a6',
    color: '#ffffff',
    border: 'none',
    borderRadius: '6px',
    fontWeight: 600,
    fontSize: '0.8rem',
    cursor: 'pointer',
  },
};
