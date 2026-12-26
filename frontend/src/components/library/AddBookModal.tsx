import React, { useState } from 'react';
import { AddBookInventoryData, BookCondition } from '../../types/library';
import { PlusCircle, X, Loader2, AlertCircle } from 'lucide-react';

interface AddBookModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (data: AddBookInventoryData) => Promise<void>;
}

export const AddBookModal: React.FC<AddBookModalProps> = ({ isOpen, onClose, onSuccess }) => {
  const [title, setTitle] = useState('');
  const [author, setAuthor] = useState('');
  const [isbn, setIsbn] = useState('');
  const [genre, setGenre] = useState('Fiction');
  const [description, setDescription] = useState('');
  const [coverImageUrl, setCoverImageUrl] = useState('');
  const [totalCopies, setTotalCopies] = useState<number>(3);
  const [rentalPricePerDay, setRentalPricePerDay] = useState<number>(2.0);
  const [securityDeposit, setSecurityDeposit] = useState<number>(20.0);
  const [condition, setCondition] = useState<BookCondition>('good');
  const [baselinePhotoUrl, setBaselinePhotoUrl] = useState('');

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      await onSuccess({
        title,
        author,
        isbn,
        genre: genre || undefined,
        description: description || undefined,
        cover_image_url: coverImageUrl || undefined,
        total_copies: totalCopies,
        rental_price_per_day: rentalPricePerDay,
        security_deposit: securityDeposit,
        condition,
        baseline_photo_url: baselinePhotoUrl || undefined,
      });
      onClose();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to add book to inventory.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div style={styles.overlay}>
      <div className="modal-surface" style={styles.modal}>
        <div style={styles.modalHeader}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
            <PlusCircle size={22} color="#6542a6" />
            <h3 style={styles.modalTitle}>Stock a Book in Library</h3>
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

        <form onSubmit={handleSubmit} style={styles.form}>
          <div style={styles.sectionHeading}>📖 Book Details</div>
          <div className="responsive-row" style={styles.row}>
            <div style={styles.formGroup}>
              <label style={styles.label}>Book Title</label>
              <input
                type="text"
                required
                placeholder="e.g. Sapiens: A Brief History of Humankind"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                style={styles.input}
              />
            </div>
            <div style={styles.formGroup}>
              <label style={styles.label}>Author</label>
              <input
                type="text"
                required
                placeholder="e.g. Yuval Noah Harari"
                value={author}
                onChange={(e) => setAuthor(e.target.value)}
                style={styles.input}
              />
            </div>
          </div>

          <div className="responsive-row" style={styles.row}>
            <div style={styles.formGroup}>
              <label style={styles.label}>ISBN (10 or 13 digits)</label>
              <input
                type="text"
                required
                placeholder="e.g. 9780062316097"
                value={isbn}
                onChange={(e) => setIsbn(e.target.value)}
                style={styles.input}
              />
            </div>
            <div style={styles.formGroup}>
              <label style={styles.label}>Genre</label>
              <input
                type="text"
                placeholder="e.g. Non-Fiction, History"
                value={genre}
                onChange={(e) => setGenre(e.target.value)}
                style={styles.input}
              />
            </div>
          </div>

          <div style={styles.formGroup}>
            <label style={styles.label}>Description / Synopsis (Optional)</label>
            <textarea
              placeholder="Short description of the book..."
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              rows={2}
              style={{ ...styles.input, resize: 'vertical' }}
            />
          </div>

          <div style={styles.sectionHeading}>🏷️ Rental Rates & Copies on Shelf</div>
          <div className="responsive-row" style={styles.row3}>
            <div style={styles.formGroup}>
              <label style={styles.label}>Physical Copies</label>
              <input
                type="number"
                min="1"
                required
                value={totalCopies}
                onChange={(e) => setTotalCopies(parseInt(e.target.value) || 1)}
                style={styles.input}
              />
            </div>

            <div style={styles.formGroup}>
              <label style={styles.label}>Daily Rent (₹/$)</label>
              <input
                type="number"
                step="0.25"
                min="0.5"
                required
                value={rentalPricePerDay}
                onChange={(e) => setRentalPricePerDay(parseFloat(e.target.value) || 0)}
                style={styles.input}
              />
            </div>

            <div style={styles.formGroup}>
              <label style={styles.label}>Security Deposit (₹/$)</label>
              <input
                type="number"
                step="1"
                min="0"
                required
                value={securityDeposit}
                onChange={(e) => setSecurityDeposit(parseFloat(e.target.value) || 0)}
                style={styles.input}
              />
            </div>
          </div>

          <div className="responsive-row" style={styles.row}>
            <div style={styles.formGroup}>
              <label style={styles.label}>Physical Condition</label>
              <select
                value={condition}
                onChange={(e) => setCondition(e.target.value as BookCondition)}
                style={styles.select}
              >
                <option value="new">✨ Brand New</option>
                <option value="good">👍 Good / Gently Used</option>
                <option value="fair">📖 Fair / Readable</option>
              </select>
            </div>

            <div style={styles.formGroup}>
              <label style={styles.label}>Cover Image URL (Optional)</label>
              <input
                type="url"
                placeholder="https://..."
                value={coverImageUrl}
                onChange={(e) => setCoverImageUrl(e.target.value)}
                style={styles.input}
              />
            </div>
          </div>

          <div style={styles.formGroup}>
            <label style={styles.label}>Baseline Condition Photo URL (For Damage Check)</label>
            <input
              type="url"
              placeholder="https://..."
              value={baselinePhotoUrl}
              onChange={(e) => setBaselinePhotoUrl(e.target.value)}
              style={styles.input}
            />
          </div>

          <div style={styles.actions}>
            <button type="button" onClick={onClose} style={styles.cancelBtn}>
              Cancel
            </button>
            <button type="submit" disabled={isSubmitting} style={styles.submitBtn}>
              {isSubmitting ? (
                <span style={styles.btnContent}>
                  <Loader2 size={16} className="animate-spin" /> Adding...
                </span>
              ) : (
                'Add Book to Shelf'
              )}
            </button>
          </div>
        </form>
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
    maxWidth: '600px',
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
    padding: '8px 12px',
    marginBottom: '14px',
  },
  errorText: {
    fontSize: '0.85rem',
    color: '#991b1b',
  },
  form: {
    display: 'flex',
    flexDirection: 'column',
    gap: '12px',
  },
  sectionHeading: {
    fontSize: '0.9rem',
    fontWeight: 700,
    color: '#4b5563',
    marginTop: '6px',
  },
  row: {
    display: 'flex',
    gap: '12px',
  },
  row3: {
    display: 'flex',
    gap: '10px',
  },
  formGroup: {
    flex: 1,
    display: 'flex',
    flexDirection: 'column',
    gap: '4px',
  },
  label: {
    fontSize: '0.8rem',
    fontWeight: 600,
    color: '#374151',
  },
  input: {
    padding: '8px 10px',
    borderRadius: '6px',
    border: '1px solid #d1d5db',
    fontSize: '0.9rem',
    outline: 'none',
  },
  select: {
    padding: '8px 10px',
    borderRadius: '6px',
    border: '1px solid #d1d5db',
    backgroundColor: '#ffffff',
    fontSize: '0.9rem',
    outline: 'none',
  },
  actions: {
    display: 'flex',
    justifyContent: 'flex-end',
    gap: '10px',
    marginTop: '16px',
    paddingTop: '12px',
    borderTop: '1px solid #f3f4f6',
  },
  cancelBtn: {
    padding: '8px 16px',
    backgroundColor: '#f3f4f6',
    border: '1px solid #d1d5db',
    borderRadius: '6px',
    color: '#374151',
    fontWeight: 600,
    cursor: 'pointer',
  },
  submitBtn: {
    padding: '8px 18px',
    backgroundColor: '#6542a6',
    color: '#ffffff',
    border: 'none',
    borderRadius: '6px',
    fontWeight: 600,
    cursor: 'pointer',
  },
  btnContent: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
  },
};
