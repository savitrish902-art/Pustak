import React from 'react';
import { BookDiscoveryItem } from '../../services/bookService';
import { BookOpen, MapPin, ArrowRight } from 'lucide-react';

interface BookDiscoveryCardProps {
  item: BookDiscoveryItem;
  onSelect: (item: BookDiscoveryItem) => void;
}

export const BookDiscoveryCard: React.FC<BookDiscoveryCardProps> = ({ item, onSelect }) => {
  const { book, closest_distance_km, min_rental_price_per_day, min_security_deposit, total_available_copies_nearby, nearby_libraries } = item;
  const closestLib = nearby_libraries[0];

  return (
    <div style={styles.card}>
      <div style={styles.coverWrapper}>
        {book.cover_image_url ? (
          <img src={book.cover_image_url} alt={book.title} style={styles.coverImg} />
        ) : (
          <div style={styles.coverPlaceholder}>
            <BookOpen size={40} color="#93c5fd" />
            <span style={styles.coverGenre}>{book.genre || 'Book'}</span>
          </div>
        )}
        <div style={styles.distanceBadge}>
          <MapPin size={13} style={{ marginRight: '3px' }} />
          {closest_distance_km.toFixed(1)} km away
        </div>
      </div>

      <div style={styles.content}>
        <div style={styles.genreTag}>{book.genre || 'General'}</div>
        <h3 style={styles.title} title={book.title}>
          {book.title}
        </h3>
        <p style={styles.author}>by {book.author}</p>

        <div style={styles.libraryInfo}>
          <span style={styles.libName}>🏛️ {closestLib?.library_name}</span>
          <span style={styles.copiesTag}>
            {total_available_copies_nearby} {total_available_copies_nearby === 1 ? 'copy' : 'copies'} available
          </span>
        </div>

        <div style={styles.pricingBox}>
          <div>
            <div style={styles.rateLabel}>Daily Rent</div>
            <div style={styles.rateVal}>₹{min_rental_price_per_day.toFixed(2)}<span style={{ fontSize: '0.75rem', fontWeight: 400 }}>/day</span></div>
          </div>
          <div>
            <div style={styles.rateLabel}>Deposit</div>
            <div style={styles.depositVal}>₹{min_security_deposit.toFixed(2)}</div>
          </div>
        </div>

        <button onClick={() => onSelect(item)} style={styles.rentBtn}>
          Rent This Book <ArrowRight size={15} />
        </button>
      </div>
    </div>
  );
};

const styles: { [key: string]: React.CSSProperties } = {
  card: {
    backgroundColor: '#ffffff',
    borderRadius: '12px',
    border: '1px solid #e5e7eb',
    overflow: 'hidden',
    boxShadow: '0 2px 4px rgba(0, 0, 0, 0.05)',
    display: 'flex',
    flexDirection: 'column',
    transition: 'transform 0.2s, box-shadow 0.2s',
  },
  coverWrapper: {
    height: '160px',
    backgroundColor: '#1e3a8a',
    position: 'relative',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    overflow: 'hidden',
  },
  coverImg: {
    width: '100%',
    height: '100%',
    objectFit: 'cover',
  },
  coverPlaceholder: {
    display: 'flex',
    flexDirection: 'column',
    alignItems: 'center',
    gap: '6px',
  },
  coverGenre: {
    color: '#bfdbfe',
    fontSize: '0.75rem',
    fontWeight: 600,
    textTransform: 'uppercase',
    letterSpacing: '0.05em',
  },
  distanceBadge: {
    position: 'absolute',
    bottom: '10px',
    right: '10px',
    backgroundColor: 'rgba(17, 24, 39, 0.85)',
    color: '#ffffff',
    padding: '4px 8px',
    borderRadius: '6px',
    fontSize: '0.75rem',
    fontWeight: 600,
    display: 'flex',
    alignItems: 'center',
    backdropFilter: 'blur(4px)',
  },
  content: {
    padding: '16px',
    display: 'flex',
    flexDirection: 'column',
    flex: 1,
  },
  genreTag: {
    fontSize: '0.7rem',
    fontWeight: 700,
    color: '#2563eb',
    textTransform: 'uppercase',
    letterSpacing: '0.04em',
    marginBottom: '4px',
  },
  title: {
    fontSize: '1.05rem',
    fontWeight: 700,
    color: '#111827',
    marginBottom: '2px',
    lineHeight: 1.3,
    display: '-webkit-box',
    WebkitLineClamp: 2,
    WebkitBoxOrient: 'vertical',
    overflow: 'hidden',
  },
  author: {
    fontSize: '0.85rem',
    color: '#6b7280',
    marginBottom: '10px',
  },
  libraryInfo: {
    backgroundColor: '#f9fafb',
    borderRadius: '6px',
    padding: '8px 10px',
    display: 'flex',
    flexDirection: 'column',
    gap: '4px',
    marginBottom: '12px',
  },
  libName: {
    fontSize: '0.8rem',
    fontWeight: 600,
    color: '#374151',
    whiteSpace: 'nowrap',
    overflow: 'hidden',
    textOverflow: 'ellipsis',
  },
  copiesTag: {
    fontSize: '0.75rem',
    color: '#059669',
    fontWeight: 600,
  },
  pricingBox: {
    display: 'flex',
    justifyContent: 'space-between',
    padding: '8px 0',
    borderTop: '1px solid #f3f4f6',
    borderBottom: '1px solid #f3f4f6',
    marginBottom: '14px',
  },
  rateLabel: {
    fontSize: '0.7rem',
    color: '#6b7280',
    fontWeight: 500,
  },
  rateVal: {
    fontSize: '1rem',
    fontWeight: 800,
    color: '#15803d',
  },
  depositVal: {
    fontSize: '0.95rem',
    fontWeight: 700,
    color: '#4b5563',
  },
  rentBtn: {
    marginTop: 'auto',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '6px',
    padding: '10px',
    backgroundColor: '#2563eb',
    color: '#ffffff',
    borderRadius: '6px',
    border: 'none',
    fontWeight: 600,
    fontSize: '0.9rem',
    cursor: 'pointer',
    transition: 'background-color 0.2s',
  },
};
