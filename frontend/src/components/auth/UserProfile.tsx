import React from 'react';
import { useAuth } from '../../context/AuthContext';
import { LogOut, User, Mail, MapPin, ShieldCheck, CheckCircle2 } from 'lucide-react';

export const UserProfile: React.FC = () => {
  const { user, logout } = useAuth();

  if (!user) return null;

  const getRoleBadge = (role: string) => {
    switch (role) {
      case 'reader':
        return { label: 'Reader', bg: '#eff6ff', color: '#1d4ed8', border: '#bfdbfe' };
      case 'library_owner':
        return { label: 'Library Owner', bg: '#fef3c7', color: '#b45309', border: '#fde68a' };
      case 'delivery_partner':
        return { label: 'Delivery Partner', bg: '#f0fdf4', color: '#15803d', border: '#bbf7d0' };
      case 'admin':
        return { label: 'Platform Admin', bg: '#fdf2f8', color: '#be185d', border: '#fbcfe8' };
      default:
        return { label: role, bg: '#f3f4f6', color: '#374151', border: '#e5e7eb' };
    }
  };

  const badge = getRoleBadge(user.role);

  return (
    <div style={styles.card}>
      <div style={styles.header}>
        <div style={styles.avatar}>
          <User size={36} color="#1d4ed8" />
        </div>
        <h2 style={styles.name}>{user.full_name}</h2>
        <div
          style={{
            ...styles.badge,
            backgroundColor: badge.bg,
            color: badge.color,
            borderColor: badge.border,
          }}
        >
          <ShieldCheck size={14} style={{ marginRight: '4px' }} />
          {badge.label}
        </div>
      </div>

      <div style={styles.statusBox}>
        <CheckCircle2 size={18} color="#10b981" />
        <span style={styles.statusText}>
          Authentication verified with JWT token (Active Session)
        </span>
      </div>

      <div style={styles.detailsList}>
        <div style={styles.detailItem}>
          <Mail size={16} color="#6b7280" />
          <span style={styles.detailLabel}>Email:</span>
          <span style={styles.detailValue}>{user.email}</span>
        </div>

        {user.address && (
          <div style={styles.detailItem}>
            <MapPin size={16} color="#6b7280" />
            <span style={styles.detailLabel}>Address:</span>
            <span style={styles.detailValue}>{user.address}</span>
          </div>
        )}

        {user.latitude && user.longitude && (
          <div style={styles.detailItem}>
            <MapPin size={16} color="#6b7280" />
            <span style={styles.detailLabel}>Coordinates:</span>
            <span style={styles.detailValue}>
              {user.latitude.toFixed(4)}, {user.longitude.toFixed(4)}
            </span>
          </div>
        )}
      </div>

      <button onClick={logout} style={styles.logoutBtn}>
        <LogOut size={16} /> Sign Out
      </button>
    </div>
  );
};

const styles: { [key: string]: React.CSSProperties } = {
  card: {
    backgroundColor: '#ffffff',
    borderRadius: '12px',
    boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
    padding: '32px',
    width: '100%',
    maxWidth: '500px',
    margin: '0 auto',
    border: '1px solid #e5e7eb',
  },
  header: {
    textAlign: 'center',
    marginBottom: '20px',
  },
  avatar: {
    width: '64px',
    height: '64px',
    backgroundColor: '#eff6ff',
    borderRadius: '50%',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    margin: '0 auto 12px auto',
    border: '2px solid #bfdbfe',
  },
  name: {
    fontSize: '1.4rem',
    fontWeight: 700,
    color: '#111827',
    marginBottom: '6px',
  },
  badge: {
    display: 'inline-flex',
    alignItems: 'center',
    padding: '4px 12px',
    borderRadius: '9999px',
    fontSize: '0.85rem',
    fontWeight: 600,
    border: '1px solid transparent',
  },
  statusBox: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    backgroundColor: '#f0fdf4',
    border: '1px solid #bbf7d0',
    borderRadius: '8px',
    padding: '10px 14px',
    marginBottom: '20px',
  },
  statusText: {
    fontSize: '0.85rem',
    color: '#166534',
    fontWeight: 500,
  },
  detailsList: {
    display: 'flex',
    flexDirection: 'column',
    gap: '12px',
    padding: '16px 0',
    borderTop: '1px solid #f3f4f6',
    borderBottom: '1px solid #f3f4f6',
    marginBottom: '20px',
  },
  detailItem: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
    fontSize: '0.9rem',
  },
  detailLabel: {
    fontWeight: 600,
    color: '#4b5563',
  },
  detailValue: {
    color: '#1f2937',
  },
  logoutBtn: {
    width: '100%',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '8px',
    padding: '11px',
    backgroundColor: '#fef2f2',
    color: '#b91c1c',
    border: '1px solid #fecaca',
    borderRadius: '6px',
    fontSize: '0.95rem',
    fontWeight: 600,
    cursor: 'pointer',
    transition: 'all 0.2s',
  },
};
