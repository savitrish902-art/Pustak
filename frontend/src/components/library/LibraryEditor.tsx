import React, { useState } from 'react';
import { libraryService } from '../../services/libraryService';
import { Library } from '../../types/library';

interface Props {
  library: Library;
  onCancel: () => void;
  onSaved: (library: Library) => void;
}

export const LibraryEditor: React.FC<Props> = ({ library, onCancel, onSaved }) => {
  const [name, setName] = useState(library.name);
  const [address, setAddress] = useState(library.address);
  const [phone, setPhone] = useState(library.phone ?? '');
  const [latitude, setLatitude] = useState(String(library.latitude));
  const [longitude, setLongitude] = useState(String(library.longitude));
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const [locating, setLocating] = useState(false);

  const locate = () => {
    if (!navigator.geolocation) { setError('Location is unavailable in this browser.'); return; }
    setLocating(true); setError('');
    navigator.geolocation.getCurrentPosition(position => {
      setLatitude(String(position.coords.latitude)); setLongitude(String(position.coords.longitude)); setLocating(false);
    }, () => { setError('Could not access your location. Enter coordinates manually.'); setLocating(false); }, { timeout: 10000 });
  };

  const save = async (event: React.FormEvent) => {
    event.preventDefault(); setError(''); setSaving(true);
    try {
      const updated = await libraryService.updateMyLibrary({ name: name.trim(), address: address.trim(),
        phone: phone.trim() || null, latitude: Number(latitude), longitude: Number(longitude) });
      onSaved(updated);
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Could not save library details. Check your entries.');
    } finally { setSaving(false); }
  };

  const input: React.CSSProperties = { display: 'block', width: '100%', boxSizing: 'border-box', padding: 9,
    marginTop: 4, border: '1px solid #cbd5e1', borderRadius: 6 };
  return <form onSubmit={save} style={{ display: 'grid', gap: 12, padding: 20, borderRadius: 10, background: '#fff', border: '1px solid #dbeafe' }}>
    <h3 style={{ margin: 0 }}>Edit library details</h3>
    <p style={{ margin: 0, color: '#475569' }}>Name and location changes require admin review. Location changes are unavailable while rentals are open.</p>
    <label>Library name<input style={input} required minLength={2} maxLength={150} value={name} onChange={e => setName(e.target.value)} /></label>
    <label>Address<input style={input} required minLength={5} maxLength={255} value={address} onChange={e => setAddress(e.target.value)} /></label>
    <label>Phone<input style={input} type="tel" maxLength={20} value={phone} onChange={e => setPhone(e.target.value)} /></label>
    <label>Latitude<input style={input} type="number" min="-90" max="90" step="any" required value={latitude} onChange={e => setLatitude(e.target.value)} /></label>
    <label>Longitude<input style={input} type="number" min="-180" max="180" step="any" required value={longitude} onChange={e => setLongitude(e.target.value)} /></label>
    <button type="button" onClick={locate} disabled={locating}>{locating ? 'Finding location…' : 'Use current location'}</button>
    {error && <p role="alert" style={{ color: '#b91c1c' }}>{error}</p>}
    <div style={{ display: 'flex', gap: 8 }}>
      <button type="submit" disabled={saving || locating}>{saving ? 'Saving…' : 'Save library'}</button>
      <button type="button" disabled={saving} onClick={onCancel}>Cancel</button>
    </div>
  </form>;
};
