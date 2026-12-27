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
import { useSavedBooks } from './hooks/useSavedBooks';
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
  Menu,
  X,
  Bookmark,
} from 'lucide-react';

const AppContent: React.FC = () => {
  const { user, isAuthenticated, isLoading, logout } = useAuth();
  const [authMode, setAuthMode] = useState<'login' | 'register' | 'forgot' | 'verify'>('login');
  const [resetToken, setResetToken] = useState<string | null>(() => new URLSearchParams(window.location.hash.slice(1)).get('reset'));
  const [verifyToken, setVerifyToken] = useState<string | null>(() => new URLSearchParams(window.location.hash.slice(1)).get('verify'));
  const [activeTab, setActiveTab] = useState<'browse' | 'dashboard' | 'my-rentals' | 'saved' | 'deliveries' | 'admin' | 'profile' | 'notifications'>('browse');
  const savedBooks = useSavedBooks(user?.role === 'reader' ? user.id : undefined);
  const notifications = useNotifications(user?.id);
  const [showAuthModal, setShowAuthModal] = useState<boolean>(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [notice, setNotice] = useState('');

  useEffect(() => {
    if (resetToken || verifyToken) window.history.replaceState(null, '', window.location.pathname + window.location.search);
  }, [resetToken, verifyToken]);

  useEffect(() => {
    if (user?.role === 'delivery_partner') {
      setActiveTab('deliveries');
    }
  }, [user?.role]);

  useEffect(() => {
    if (isAuthenticated) {
      setShowAuthModal(false);
      setMenuOpen(false);
    }
  }, [isAuthenticated]);

  useEffect(() => {
    if (!showAuthModal) return;
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setShowAuthModal(false);
    };
    window.addEventListener('keydown', closeOnEscape);
    return () => window.removeEventListener('keydown', closeOnEscape);
  }, [showAuthModal]);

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
      <nav className="site-nav" aria-label="Main navigation" onKeyDown={(event) => {
        if (event.key === 'Escape') setMenuOpen(false);
      }}>
        <button className="brand" onClick={() => { setActiveTab('browse'); setMenuOpen(false); }}>
          <span className="brand-mark">
            <BookOpen size={24} color="#ffffff" />
          </span>
          <span className="brand-text">
            <span className="brand-title">PUSTAK</span>
            <span className="brand-subtitle">Neighborhood book rentals</span>
          </span>
        </button>

        <button className="nav-menu-toggle" aria-expanded={menuOpen} aria-controls="site-navigation"
          onClick={() => setMenuOpen(open => !open)}>
          {menuOpen ? <X size={19} /> : <Menu size={19} />} {menuOpen ? 'Close' : 'Menu'}
        </button>
        <div id="site-navigation" className={`nav-actions${menuOpen ? ' is-open' : ''}`}
          onClick={(event) => { if ((event.target as HTMLElement).closest('button')) setMenuOpen(false); }}>

          <button
            onClick={() => setActiveTab('browse')}
            style={{
              ...styles.tabBtn,
              backgroundColor: activeTab === 'browse' ? '#eae0fa' : 'transparent',
              color: activeTab === 'browse' ? '#6542a6' : '#514663',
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
                    backgroundColor: activeTab === 'my-rentals' ? '#eae0fa' : 'transparent',
                    color: activeTab === 'my-rentals' ? '#6542a6' : '#514663',
                  }}
                >
                  <PackageCheck size={16} /> My Rentals
                </button>
              )}
              {user.role === 'reader' && <button onClick={() => setActiveTab('saved')} style={styles.tabBtn}>
                <Bookmark size={16} /> Reading List
              </button>}

              {user.role === 'library_owner' && (
                <button
                  onClick={() => setActiveTab('dashboard')}
                  style={{
                    ...styles.tabBtn,
                    backgroundColor: activeTab === 'dashboard' ? '#eae0fa' : 'transparent',
                    color: activeTab === 'dashboard' ? '#6542a6' : '#514663',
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
                    backgroundColor: activeTab === 'deliveries' ? '#eae0fa' : 'transparent',
                    color: activeTab === 'deliveries' ? '#6542a6' : '#514663',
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
                  backgroundColor: activeTab === 'profile' ? '#eae0fa' : 'transparent',
                  color: activeTab === 'profile' ? '#6542a6' : '#514663',
                }}
              >
                <User size={16} /> Profile
              </button>

              <button onClick={() => { logout(); setActiveTab('browse'); }} style={styles.navLogoutBtn} title="Sign Out" aria-label="Sign Out">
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
        ) : activeTab === 'saved' && user?.role === 'reader' ? (
          <section className="reading-list">
            <h1>Your reading list</h1>
            <p>Books you have saved for later.</p>
            {savedBooks.error && <p role="alert">{savedBooks.error}</p>}
            {savedBooks.loading ? <p>Loading your list…</p> : savedBooks.books.length === 0 ? (
              <div className="empty-library">
                <Bookmark size={26} />
                <h2>No saved books yet</h2>
                <p>Save a book while browsing to find it here.</p>
                <button onClick={() => setActiveTab('browse')}>Browse Books</button>
              </div>
            ) : savedBooks.books.map(book => (
              <article className="saved-book-row" key={book.id}>
                <div><h2>{book.title}</h2><p>{book.author} · {book.genre || 'General'}</p></div>
                <button disabled={savedBooks.pending.includes(book.id)} onClick={() => void savedBooks.toggle(book)}>Remove</button>
              </article>
            ))}
          </section>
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
              savedBooks={savedBooks}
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
          <div className="auth-modal-card" role="dialog" aria-modal="true" aria-label="Account access"
            style={styles.authModalCard} onClick={(e) => e.stopPropagation()}>
            <button className="auth-close" aria-label="Close sign in" onClick={() => setShowAuthModal(false)}><X size={18} /></button>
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
    backgroundColor: '#f7f4fc',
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
    color: '#33234f',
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
    backgroundColor: '#6542a6',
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
