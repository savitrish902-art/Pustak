import React, { useState, useEffect } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { LoginForm } from './components/auth/LoginForm';
import { RegisterForm } from './components/auth/RegisterForm';
import { PasswordRecovery } from './components/auth/PasswordRecovery';
import { EmailVerification } from './components/auth/EmailVerification';
import { UserProfile } from './components/auth/UserProfile';
import { LibraryDashboard } from './components/library/LibraryDashboard';
import { ReaderDiscoveryView } from './components/reader/ReaderDiscoveryView';
import { LibraryHero } from './components/reader/LibraryHero';
import { MyRentalsView } from './components/reader/MyRentalsView';
import { DeliveryPartnerDashboard } from './components/delivery/DeliveryPartnerDashboard';
import { AdminDashboard } from './components/admin/AdminDashboard';
import { NotificationsView } from './components/NotificationsView';
import { useNotifications } from './hooks/useNotifications';
import {
  BookOpen,
  User,
  Building2,
  Compass,
  PackageCheck,
  Truck,
  ShieldCheck,
  LogOut,
  LogIn,
  Bell,
} from 'lucide-react';

const AppContent: React.FC = () => {
  const { user, isAuthenticated, isLoading, logout } = useAuth();
  const [authMode, setAuthMode] = useState<'login' | 'register' | 'forgot' | 'verify'>('login');
  const [resetToken, setResetToken] = useState<string | null>(() => new URLSearchParams(window.location.hash.slice(1)).get('reset'));
  const [verifyToken, setVerifyToken] = useState<string | null>(() => new URLSearchParams(window.location.hash.slice(1)).get('verify'));
  const [activeTab, setActiveTab] = useState<'browse' | 'dashboard' | 'my-rentals' | 'deliveries' | 'admin' | 'profile' | 'notifications'>('browse');
  const notifications = useNotifications(user?.id);
  const [showAuthModal, setShowAuthModal] = useState<boolean>(false);
  const [notice, setNotice] = useState('');

  useEffect(() => {
    if (resetToken || verifyToken) window.history.replaceState(null, '', window.location.pathname + window.location.search);
  }, [resetToken, verifyToken]);

  useEffect(() => {
    if (user?.role === 'delivery_partner') {
      setActiveTab('deliveries');
    }
  }, [user?.role]);

  if (isLoading) {
    return (
      <div style={styles.loadingContainer}>
        <p style={{ color: '#6b7280' }}>Loading PUSTAK platform...</p>
      </div>
    );
  }

  return (
    <div style={styles.container}>
      {/* Top Navigation Bar */}
      <nav className="site-nav" aria-label="Main navigation">
        <button className="brand" onClick={() => setActiveTab('browse')}>
          <span className="brand-mark">
            <BookOpen size={24} color="#ffffff" />
          </span>
          <span className="brand-text">
            <span className="brand-title">PUSTAK</span>
            <span className="brand-subtitle">Neighborhood book rentals</span>
          </span>
        </button>

        <div className="nav-actions">

          <button
            onClick={() => setActiveTab('browse')}
            style={{
              ...styles.tabBtn,
              backgroundColor: activeTab === 'browse' ? '#e5eddf' : 'transparent',
              color: activeTab === 'browse' ? '#28543d' : '#46534a',
            }}
          >
            <Compass size={16} /> Browse Books
          </button>

          {isAuthenticated && user ? (
            <div className="nav-user-controls">
              {user.role === 'reader' && (
                <button
                  onClick={() => setActiveTab('my-rentals')}
                  style={{
                    ...styles.tabBtn,
                    backgroundColor: activeTab === 'my-rentals' ? '#e5eddf' : 'transparent',
                    color: activeTab === 'my-rentals' ? '#28543d' : '#46534a',
                  }}
                >
                  <PackageCheck size={16} /> My Rentals
                </button>
              )}

              {user.role === 'library_owner' && (
                <button
                  onClick={() => setActiveTab('dashboard')}
                  style={{
                    ...styles.tabBtn,
                    backgroundColor: activeTab === 'dashboard' ? '#e5eddf' : 'transparent',
                    color: activeTab === 'dashboard' ? '#28543d' : '#46534a',
                  }}
                >
                  <Building2 size={16} /> My Library
                </button>
              )}

              {user.role === 'delivery_partner' && (
                <button
                  onClick={() => setActiveTab('deliveries')}
                  style={{
                    ...styles.tabBtn,
                    backgroundColor: activeTab === 'deliveries' ? '#e5eddf' : 'transparent',
                    color: activeTab === 'deliveries' ? '#28543d' : '#46534a',
                  }}
                >
                  <Truck size={16} /> Deliveries
                </button>
              )}

              {user.role === 'admin' && <button onClick={() => setActiveTab('admin')} style={styles.tabBtn}>
                <ShieldCheck size={16} /> Admin
              </button>}

              <button onClick={() => setActiveTab('notifications')} style={styles.tabBtn} aria-label={`Notifications, ${notifications.unread} unread`}>
                <Bell size={16} /> Notifications {notifications.unread > 0 && `(${notifications.unread})`}
              </button>

              <button
                onClick={() => setActiveTab('profile')}
                style={{
                  ...styles.tabBtn,
                  backgroundColor: activeTab === 'profile' ? '#e5eddf' : 'transparent',
                  color: activeTab === 'profile' ? '#28543d' : '#46534a',
                }}
              >
                <User size={16} /> Profile
              </button>

              <button onClick={logout} style={styles.navLogoutBtn} title="Sign Out">
                <LogOut size={16} />
              </button>
            </div>
          ) : (
            <button onClick={() => setShowAuthModal(true)} style={styles.signInNavBtn}>
              <LogIn size={16} /> Sign In / Register
            </button>
          )}
        </div>
      </nav>

      {/* Main Content Area */}
      <main className="site-main">
        {notice && <div role="status" style={{ padding: '12px', marginBottom: '16px', background: '#f0fdf4', color: '#166534', borderRadius: '8px' }}>
          {notice} <button onClick={() => setNotice('')} style={{ marginLeft: '8px', cursor: 'pointer' }}>Dismiss</button>
        </div>}
        {activeTab === 'notifications' && isAuthenticated ? (
          <NotificationsView notifications={notifications} />
        ) : activeTab === 'profile' && isAuthenticated ? (
          <UserProfile onPasswordChanged={() => {
            logout();
            setActiveTab('browse');
            setNotice('Password changed. Please sign in again on all devices.');
          }} />
        ) : activeTab === 'my-rentals' && isAuthenticated ? (
          <MyRentalsView />
        ) : activeTab === 'dashboard' && isAuthenticated && user?.role === 'library_owner' ? (
          <LibraryDashboard />
        ) : activeTab === 'deliveries' && isAuthenticated && user?.role === 'delivery_partner' ? (
          <DeliveryPartnerDashboard />
        ) : activeTab === 'admin' && isAuthenticated && user?.role === 'admin' ? (
          <AdminDashboard />
        ) : (
          <div>
            <LibraryHero />

            <ReaderDiscoveryView
              onRentSuccess={() => {
                // Switch reader to their My Rentals view after placing an order!
                setActiveTab('my-rentals');
              }}
              onRequireAuth={() => {
                setShowAuthModal(true);
              }}
            />
          </div>
        )}
      </main>

      {/* Auth Modal */}
      {showAuthModal && !isAuthenticated && !resetToken && !verifyToken && (
        <div style={styles.modalOverlay} onClick={() => setShowAuthModal(false)}>
          <div style={styles.authModalCard} onClick={(e) => e.stopPropagation()}>
            {authMode === 'login' ? (
              <LoginForm onSwitchToRegister={() => setAuthMode('register')} onForgotPassword={() => setAuthMode('forgot')}
                onVerifyEmail={() => setAuthMode('verify')} />
            ) : authMode === 'register' ? (
              <RegisterForm onSwitchToLogin={() => setAuthMode('login')} />
            ) : authMode === 'forgot' ? (
              <PasswordRecovery onBack={() => setAuthMode('login')} onReset={() => {}} />
            ) : (
              <EmailVerification onBack={() => setAuthMode('login')} onVerified={() => {}} />
            )}
          </div>
        </div>
      )}

      {resetToken && <div style={styles.modalOverlay}>
        <PasswordRecovery token={resetToken} onBack={() => {
          setResetToken(null); setAuthMode('login'); setShowAuthModal(!isAuthenticated);
        }} onReset={() => {
          setResetToken(null); logout(); setActiveTab('browse'); setAuthMode('login'); setShowAuthModal(false);
          setNotice('Password reset. Please sign in with your new password.');
        }} />
      </div>}

      {verifyToken && <div style={styles.modalOverlay}>
        <EmailVerification token={verifyToken} onBack={() => {
          setVerifyToken(null); setAuthMode('login'); setShowAuthModal(!isAuthenticated);
        }} onVerified={() => {
          setVerifyToken(null); logout(); setActiveTab('browse'); setShowAuthModal(false);
          setNotice('Email verified. Please sign in to continue.');
        }} />
      </div>}

      {/* Footer */}
      <footer className="site-footer">
        <span className="footer-brand">PUSTAK</span>
        <span>Connecting readers with neighborhood libraries.</span>
      </footer>
    </div>
  );
};

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <AppContent />
    </AuthProvider>
  );
};

export default App;

const styles: { [key: string]: React.CSSProperties } = {
  container: {
    minHeight: '100vh',
    display: 'flex',
    flexDirection: 'column',
    backgroundColor: '#f7f6ef',
    fontFamily: 'Inter, system-ui, -apple-system, sans-serif',
  },
  loadingContainer: {
    minHeight: '100vh',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  nav: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: '14px 32px',
    backgroundColor: '#ffffff',
    borderBottom: '1px solid #e5e7eb',
    position: 'sticky',
    top: 0,
    zIndex: 100,
  },
  logoGroup: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px',
    cursor: 'pointer',
  },
  logoIcon: {
    width: '40px',
    height: '40px',
    backgroundColor: '#244c36',
    borderRadius: '10px',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
  },
  brandTitle: {
    fontSize: '1.35rem',
    fontWeight: 800,
    color: '#254631',
    margin: 0,
    lineHeight: 1.1,
  },
  brandSubtitle: {
    fontSize: '0.75rem',
    color: '#6b7280',
    fontWeight: 500,
  },
  navRight: {
    display: 'flex',
    alignItems: 'center',
    gap: '14px',
  },
  phaseBadge: {
    display: 'inline-flex',
    alignItems: 'center',
    gap: '6px',
    padding: '5px 12px',
    backgroundColor: '#ecfdf5',
    color: '#065f46',
    borderRadius: '9999px',
    fontSize: '0.78rem',
    fontWeight: 600,
    border: '1px solid #a7f3d0',
  },
  navUserControls: {
    display: 'flex',
    alignItems: 'center',
    gap: '8px',
  },
  tabBtn: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    padding: '7px 12px',
    borderRadius: '9px',
    border: '1px solid transparent',
    fontSize: '0.85rem',
    fontWeight: 600,
    cursor: 'pointer',
    transition: 'all 0.2s',
  },
  signInNavBtn: {
    display: 'flex',
    alignItems: 'center',
    gap: '6px',
    padding: '8px 16px',
    backgroundColor: '#28543d',
    color: '#ffffff',
    borderRadius: '10px',
    border: 'none',
    fontSize: '0.85rem',
    fontWeight: 600,
    cursor: 'pointer',
  },
  navLogoutBtn: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    padding: '8px',
    borderRadius: '6px',
    border: '1px solid #fecaca',
    backgroundColor: '#fef2f2',
    color: '#b91c1c',
    cursor: 'pointer',
  },
  main: {
    flex: 1,
    maxWidth: '1050px',
    width: '100%',
    margin: '0 auto',
    padding: '32px 20px',
  },
  heroSection: {
    textAlign: 'center',
    marginBottom: '28px',
  },
  heroTitle: {
    fontSize: '1.9rem',
    fontWeight: 800,
    color: '#111827',
    marginBottom: '8px',
  },
  heroText: {
    fontSize: '1rem',
    color: '#4b5563',
    maxWidth: '580px',
    margin: '0 auto',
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
  authModalCard: {
    width: '100%',
    maxWidth: '460px',
  },
  footer: {
    backgroundColor: '#ffffff',
    borderTop: '1px solid #e5e7eb',
    padding: '18px',
    textAlign: 'center',
  },
  footerText: {
    fontSize: '0.85rem',
    color: '#6b7280',
    margin: 0,
  },
};
