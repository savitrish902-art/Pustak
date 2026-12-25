import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { UserPlus, AlertCircle, Loader2 } from 'lucide-react';
import { UserRole } from '../../types/auth';

interface RegisterFormProps {
  onSwitchToLogin: () => void;
}

export const RegisterForm: React.FC<RegisterFormProps> = ({ onSwitchToLogin }) => {
  const { register, error, clearError } = useAuth();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [phone, setPhone] = useState('');
  const [role, setRole] = useState<UserRole>('reader');
  const [address, setAddress] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [verificationNeeded, setVerificationNeeded] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    clearError();
    setIsSubmitting(true);
    try {
      const signedIn = await register({
        full_name: fullName,
        email,
        password,
        phone: phone || undefined,
        role,
        address: address || undefined,
        // Default Delhi coordinates for demo if not specified
        latitude: 28.6139,
        longitude: 77.2090,
      });
      if (!signedIn) setVerificationNeeded(true);
    } catch {
      // Error handled by AuthContext
    } finally {
      setIsSubmitting(false);
    }
  };

  if (verificationNeeded) return <div style={styles.card}>
    <h2>Check your email</h2><p role="status">Your account was created. Use the verification link in your email before signing in.</p>
    <button onClick={onSwitchToLogin}>Back to sign in</button>
  </div>;

  return (
    <div style={styles.card}>
      <div style={styles.header}>
        <div style={styles.iconCircle}>
          <UserPlus size={24} color="#059669" />
        </div>
        <h2 style={styles.title}>Create your Account</h2>
        <p style={styles.subtitle}>Join the PUSTAK library community</p>
      </div>

      {error && (
        <div style={styles.errorAlert}>
          <AlertCircle size={18} color="#b91c1c" />
          <span style={styles.errorText}>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit} style={styles.form}>
        <div style={styles.formGroup}>
          <label style={styles.label}>Full Name</label>
          <input
            type="text"
            required
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            placeholder="John Doe"
            style={styles.input}
          />
        </div>

        <div style={styles.formGroup}>
          <label style={styles.label}>Email Address</label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="you@example.com"
            style={styles.input}
          />
        </div>

        <div style={styles.formGroup}>
          <label style={styles.label}>Password (min 6 chars)</label>
          <input
            type="password"
            required
            minLength={6}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="••••••••"
            style={styles.input}
          />
        </div>

        <div style={styles.formGroup}>
          <label style={styles.label}>Account Role</label>
          <select
            value={role}
            onChange={(e) => setRole(e.target.value as UserRole)}
            style={styles.select}
          >
            <option value="reader">📖 Reader (Rent & Read Books)</option>
            <option value="library_owner">🏛️ Library Owner (List Library & Inventory)</option>
            <option value="delivery_partner">🛵 Delivery Partner (Deliver Books)</option>
          </select>
        </div>

        <div style={styles.formGroup}>
          <label style={styles.label}>Phone Number (Optional)</label>
          <input
            type="tel"
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="+91 98765 43210"
            style={styles.input}
          />
        </div>

        <div style={styles.formGroup}>
          <label style={styles.label}>Address / City</label>
          <input
            type="text"
            value={address}
            onChange={(e) => setAddress(e.target.value)}
            placeholder="e.g. Sector 18, Noida"
            style={styles.input}
          />
        </div>

        <button type="submit" disabled={isSubmitting} style={styles.submitBtn}>
          {isSubmitting ? (
            <span style={styles.btnContent}>
              <Loader2 size={18} className="animate-spin" /> Creating Account...
            </span>
          ) : (
            'Register & Sign In'
          )}
        </button>
      </form>

      <div style={styles.footer}>
        <span style={styles.footerText}>Already have an account? </span>
        <button type="button" onClick={onSwitchToLogin} style={styles.linkBtn}>
          Sign in
        </button>
      </div>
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
    maxWidth: '460px',
    margin: '0 auto',
    border: '1px solid #e5e7eb',
  },
  header: {
    textAlign: 'center',
    marginBottom: '20px',
  },
  iconCircle: {
    width: '48px',
    height: '48px',
    backgroundColor: '#ecfdf5',
    borderRadius: '50%',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    margin: '0 auto 12px auto',
  },
  title: {
    fontSize: '1.5rem',
    fontWeight: 700,
    color: '#111827',
    marginBottom: '6px',
  },
  subtitle: {
    fontSize: '0.9rem',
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
    fontSize: '0.875rem',
    color: '#991b1b',
  },
  form: {
    display: 'flex',
    flexDirection: 'column',
    gap: '14px',
  },
  formGroup: {
    display: 'flex',
    flexDirection: 'column',
    gap: '4px',
  },
  label: {
    fontSize: '0.875rem',
    fontWeight: 600,
    color: '#374151',
  },
  input: {
    padding: '9px 12px',
    fontSize: '0.95rem',
    borderRadius: '6px',
    border: '1px solid #d1d5db',
    outline: 'none',
  },
  select: {
    padding: '9px 12px',
    fontSize: '0.95rem',
    borderRadius: '6px',
    border: '1px solid #d1d5db',
    backgroundColor: '#ffffff',
    outline: 'none',
  },
  submitBtn: {
    marginTop: '10px',
    padding: '12px',
    backgroundColor: '#059669',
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
  footer: {
    marginTop: '18px',
    textAlign: 'center',
    fontSize: '0.9rem',
  },
  footerText: {
    color: '#6b7280',
  },
  linkBtn: {
    background: 'none',
    border: 'none',
    color: '#059669',
    fontWeight: 600,
    cursor: 'pointer',
    padding: 0,
    textDecoration: 'underline',
  },
};
