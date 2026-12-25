import React, { useState } from 'react';
import { authService } from '../../services/authService';

export const EmailVerification: React.FC<{ token?: string; onBack: () => void; onVerified: () => void }> = ({ token, onBack, onVerified }) => {
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState(false);
  const [error, setError] = useState('');
  const submit = async (event: React.FormEvent) => {
    event.preventDefault(); setBusy(true); setError('');
    try {
      if (token) { await authService.verifyEmail(token); onVerified(); }
      else { await authService.requestEmailVerification(email); setSent(true); }
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Could not complete verification. Please try again.');
    } finally { setBusy(false); }
  };
  return <div style={{ padding: 28, background: '#fff', borderRadius: 12, width: 'min(420px, 85vw)', boxSizing: 'border-box' }}>
    <h2>{token ? 'Verify email address' : 'Request verification email'}</h2>
    {sent ? <p role="status">If an unverified active account exists, a link will be emailed.</p> :
      <form onSubmit={submit} style={{ display: 'grid', gap: 12 }}>
        {!token && <label>Email address<input type="email" autoComplete="email" required value={email} onChange={e => setEmail(e.target.value)} /></label>}
        {error && <p role="alert" style={{ color: '#b91c1c' }}>{error}</p>}
        <button type="submit" disabled={busy}>{busy ? 'Working…' : token ? 'Verify email' : 'Send verification link'}</button>
      </form>}
    <button onClick={onBack} style={{ marginTop: 14 }}>Back to sign in</button>
  </div>;
};
