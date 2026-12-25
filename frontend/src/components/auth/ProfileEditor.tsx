import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { User } from '../../types/auth';

interface Props {
  user: User;
  onCancel: () => void;
  onSaved: () => void;
}

export const ProfileEditor: React.FC<Props> = ({ user, onCancel, onSaved }) => {
  const { updateProfile } = useAuth();
  const [name, setName] = useState(user.full_name);
  const [phone, setPhone] = useState(user.phone ?? '');
  const [address, setAddress] = useState(user.address ?? '');
  const [latitude, setLatitude] = useState(user.latitude?.toString() ?? '');
  const [longitude, setLongitude] = useState(user.longitude?.toString() ?? '');
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);
  const [locating, setLocating] = useState(false);

  const useLocation = () => {
    if (!navigator.geolocation) {
      setError('Location is unavailable in this browser. Enter coordinates manually.');
      return;
    }
    setError('');
    setLocating(true);
    navigator.geolocation.getCurrentPosition(position => {
      setLatitude(position.coords.latitude.toString());
      setLongitude(position.coords.longitude.toString());
      setLocating(false);
    }, () => {
      setError('Location could not be accessed. Enter coordinates manually.');
      setLocating(false);
    }, { timeout: 10000 });
  };

  const save = async (event: React.FormEvent) => {
    event.preventDefault();
    setError('');
    const lat = latitude.trim() === '' ? null : Number(latitude);
    const lng = longitude.trim() === '' ? null : Number(longitude);
    if (!name.trim() || (lat === null) !== (lng === null) ||
      (lat !== null && (!Number.isFinite(lat) || lat < -90 || lat > 90)) ||
      (lng !== null && (!Number.isFinite(lng) || lng < -180 || lng > 180))) {
      setError('Enter a name and valid coordinates, or leave both coordinates blank.');
      return;
    }
    setSaving(true);
    try {
      await updateProfile({ full_name: name.trim(), phone: phone.trim() || null,
        address: address.trim() || null, latitude: lat, longitude: lng });
      onSaved();
    } catch (err: any) {
      const detail = err.response?.data?.detail;
      setError(typeof detail === 'string' ? detail : 'Could not save profile. Check the details and try again.');
    } finally {
      setSaving(false);
    }
  };

  const inputStyle: React.CSSProperties = { display: 'block', width: '100%', boxSizing: 'border-box',
    padding: '9px', marginTop: '4px', border: '1px solid #d1d5db', borderRadius: '6px' };
  return <form onSubmit={save} style={{ display: 'grid', gap: '10px', marginTop: '12px', fontSize: '0.9rem' }}>
    <h3 style={{ margin: 0 }}>Edit profile</h3>
    <label>Full name<input style={inputStyle} required maxLength={100} value={name} onChange={e => setName(e.target.value)} /></label>
    <label>Phone<input style={inputStyle} type="tel" maxLength={20} value={phone} onChange={e => setPhone(e.target.value)} /></label>
    <label>Address<input style={inputStyle} maxLength={255} value={address} onChange={e => {
      setAddress(e.target.value);
      setLatitude('');
      setLongitude('');
    }} /></label>
    <label>Latitude<input style={inputStyle} type="number" step="any" min="-90" max="90" value={latitude} onChange={e => setLatitude(e.target.value)} /></label>
    <label>Longitude<input style={inputStyle} type="number" step="any" min="-180" max="180" value={longitude} onChange={e => setLongitude(e.target.value)} /></label>
    <button type="button" onClick={useLocation} disabled={locating}>{locating ? 'Finding location…' : 'Use current location'}</button>
    {error && <p role="alert" style={{ color: '#b91c1c', margin: 0 }}>{error}</p>}
    <div style={{ display: 'flex', gap: '8px' }}>
      <button type="submit" disabled={saving || locating}>{saving ? 'Saving…' : 'Save profile'}</button>
      <button type="button" onClick={onCancel} disabled={saving}>Cancel</button>
    </div>
  </form>;
};
