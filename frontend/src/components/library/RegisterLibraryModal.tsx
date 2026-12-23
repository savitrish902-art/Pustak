import React, { useState } from 'react';
import { LibraryCreateData } from '../../types/library';
import { Building2, MapPin, Phone, AlertCircle, Loader2 } from 'lucide-react';

interface RegisterLibraryModalProps {
  onSuccess: (data: LibraryCreateData) => Promise<void>;
}

export const RegisterLibraryModal: React.FC<RegisterLibraryModalProps> = ({ onSuccess }) => {
  const [name, setName] = useState('');
  const [address, setAddress] = useState('');
  const [phone, setPhone] = useState('');
  const [latitude, setLatitude] = useState<number>(28.6139);
  const [longitude, setLongitude] = useState<number>(77.2090);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleUseCurrentLocation = () => {
    if (navigator.geolocation) {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          setLatitude(pos.coords.latitude);
          setLongitude(pos.coords.longitude);
        },
        () => {
          setError('Could not detect location. Using current coordinates.');
        }
      );
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setIsSubmitting(true);
    try {
      await onSuccess({
        name,
        address,
        phone: phone || undefined,
        latitude,
        longitude,
      });
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to register library.');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div style={styles.card}>
      <div style={styles.header}>
        <div style={styles.iconCircle}>
          <Building2 size={24} color="#b45309" />
        </div>
        <h2 style={styles.title}>Register Your Library</h2>
        <p style={styles.subtitle}>
          Register your neighborhood library. It will appear to nearby readers after an administrator approves it.
        </p>
      </div>

      {error && (
        <div style={styles.errorAlert}>
          <AlertCircle size={18} color="#b91c1c" />
          <span style={styles.errorText}>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} style={styles.form}>
        <div style={styles.formGroup}>
          <label style={styles.label}>Library Name</label>
          <input
            type="text"
            required
            placeholder="e.g. Noida Community Reading Room"
            value={name}
            onChange={(e) => setName(e.target.value)}
            style={styles.input}
          />
        </div>

        <div style={styles.formGroup}>
          <label style={styles.label}>Physical Address</label>
          <input
            type="text"
            required
            placeholder="e.g. Plot 15, Sector 62, Noida"
            value={address}
            onChange={(e) => setAddress(e.target.value)}
            style={styles.input}
          />
        </div>

        <div style={styles.formGroup}>
          <label style={styles.label}>Contact Phone Number</label>
          <div style={styles.inputWithIcon}>
            <Phone size={16} color="#9ca3af" />
            <input
              type="tel"
              placeholder="+91 98765 43210"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              style={styles.inputBare}
            />
          </div>
        </div>

        <div style={styles.coordsRow}>
          <div style={styles.formGroup}>
            <label style={styles.label}>Latitude</label>
            <input
              type="number"
              step="0.0001"
              required
              value={latitude}
              onChange={(e) => setLatitude(parseFloat(e.target.value))}
              style={styles.input}
            />
          </div>

          <div style={styles.formGroup}>
            <label style={styles.label}>Longitude</label>
            <input
              type="number"
              step="0.0001"
              required
              value={longitude}
              onChange={(e) => setLongitude(parseFloat(e.target.value))}
              style={styles.input}
            />
          </div>
        </div>

        <button
          type="button"
          onClick={handleUseCurrentLocation}
          style={styles.gpsBtn}
        >
          <MapPin size={16} /> Auto-Detect Current GPS Coordinates
        </button>

        <button type="submit" disabled={isSubmitting} style={styles.submitBtn}>
          {isSubmitting ? (
            <span style={styles.btnContent}>
              <Loader2 size={18} className="animate-spin" /> Registering...
            </span>
          ) : (
            'Complete Library Registration'
          )}
        </button>
      </form>
    </div>
  );
};

const styles: { [key: string]: React.CSSProperties } = {
  card: {
    backgroundColor: '#ffffff',
    borderRadius: '12px',
    boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
    padding: '32px',
    maxWidth: '560px',
    margin: '0 auto',
    border: '1px solid #e5e7eb',
  },
  header: {
    textAlign: 'center',
    marginBottom: '24px',
  },
  iconCircle: {
    width: '48px',
    height: '48px',
    backgroundColor: '#fef3c7',
    borderRadius: '50%',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    margin: '0 auto 12px auto',
  },
  title: {
    fontSize: '1.4rem',
    fontWeight: 700,
    color: '#111827',
    marginBottom: '6px',
  },
  subtitle: {
    fontSize: '0.9rem',
    color: '#6b7280',
    lineHeight: 1.4,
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
    fontSize: '0.875rem',
    color: '#991b1b',
  },
  form: {
    display: 'flex',
    flexDirection: 'column',
    gap: '16px',
  },
  formGroup: {
    display: 'flex',
    flexDirection: 'column',
    gap: '6px',
    flex: 1,
  },
  label: {
    fontSize: '0.875rem',
    fontWeight: 600,
    color: '#374151',
  },
  input: {
    padding: '10px 14px',
    fontSize: '0.95rem',
    borderRadius: '6px',
    border: '1px solid #d1d5db',
    outline: 'none',
  },
  inputWithIcon: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    padding: '10px 14px',
    borderRadius: '6px',
    border: '1px solid #d1d5db',
    backgroundColor: '#ffffff',
  },
  inputBare: {
    border: 'none',
    outline: 'none',
    width: '100%',
    fontSize: '0.95rem',
  },
  coordsRow: {
    display: 'flex',
    gap: '12px',
  },
  gpsBtn: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '6px',
    padding: '8px 12px',
    backgroundColor: '#f3f4f6',
    border: '1px solid #d1d5db',
    borderRadius: '6px',
    color: '#374151',
    fontSize: '0.85rem',
    fontWeight: 500,
    cursor: 'pointer',
  },
  submitBtn: {
    marginTop: '8px',
    padding: '12px',
    backgroundColor: '#d97706',
    color: '#ffffff',
    border: 'none',
    borderRadius: '6px',
    fontSize: '1rem',
    fontWeight: 600,
    cursor: 'pointer',
    transition: 'background-color 0.2s',
  },
  btnContent: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '8px',
  },
};
