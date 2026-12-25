import React, { useState } from 'react';
import { authService } from '../../services/authService';

interface Props {
  token?: string;
  onBack: () => void;
  onReset: () => void;
}

export const PasswordRecovery: React.FC<Props> = ({ token, onBack, onReset }) => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmation, setConfirmation] = useState('');
  const [sent, setSent] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError('');
    if (token && password !== confirmation) { setError('Passwords do not match.'); return; }
    setBusy(true);
    try {
      if (token) { await authService.resetPassword(token, password); onReset(); }
      else { await authService.requestPasswordReset(email); setSent(true); }
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Could not complete the request. Check your details and try again.');
    } finally { setBusy(false); }
  };

  const input: React.CSSProperties = { display: 'block', width: '100%', boxSizing: 'border-box', padding: 10,
    border: '1px solid #cbd5e1', borderRadius: 6, marginTop: 4 };
  return <div style={{ padding: 28, background: '#fff', borderRadius: 12, width: 'min(420px, 85vw)', boxSizing: 'border-box' }}>
    <h2>{token ? 'Reset password' : 'Recover account'}</h2>
    {sent ? <p role="status">If an active account exists, a reset link will be emailed. Check your inbox and spam folder.</p> :
      <form onSubmit={submit} style={{ display: 'grid', gap: 12 }}>
        {token ? <>
          <label>New password<input style={input} type="password" autoComplete="new-password" minLength={8} required value={password} onChange={e => setPassword(e.target.value)} /></label>
          <label>Confirm password<input style={input} type="password" autoComplete="new-password" required value={confirmation} onChange={e => setConfirmation(e.target.value)} /></label>
        </> : <label>Email address<input style={input} type="email" autoComplete="email" required value={email} onChange={e => setEmail(e.target.value)} /></label>}
        {error && <p role="alert" style={{ color: '#b91c1c' }}>{error}</p>}
        <button disabled={busy} type="submit">{busy ? 'Working…' : token ? 'Set new password' : 'Send reset link'}</button>
      </form>}
    <button type="button" onClick={onBack} style={{ marginTop: 14 }}>Back to sign in</button>
  </div>;
};
