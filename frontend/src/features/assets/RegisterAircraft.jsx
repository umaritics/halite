import { useState } from 'react';
import { Button } from '../../components/ui';
import { useAuth } from '../../context/AuthContext';
import { formatDetail } from '../../lib/errors';
import { assetsAPI } from './api';

const EMPTY = { tail_number: '', make: '', model: '', serial_number: '' };

function validate(form) {
  const tail = form.tail_number;
  if (!tail.trim()) return 'Enter a tail number.';
  if (/\s/.test(tail.trim())) return 'A tail number cannot contain spaces.';
  return null;
}

function failureText(err) {
  if (err.response?.status === 409) return 'An aircraft with this tail number already exists.';
  return formatDetail(err.response?.data?.detail) || 'Could not register the aircraft. Nothing was saved.';
}

// Supervisors and admins only; the server enforces the same rule.
export default function RegisterAircraft({ onRegistered }) {
  const { hasRole } = useAuth();
  const [open, setOpen] = useState(false);
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState(null);
  const [done, setDone] = useState(null);
  const [saving, setSaving] = useState(false);

  if (!hasRole('supervisor', 'admin')) return null;

  const set = (key) => (event) => setForm((current) => ({ ...current, [key]: event.target.value }));

  const submit = async (event) => {
    event.preventDefault();
    const problem = validate(form);
    setDone(null);
    if (problem) {
      setError(problem);
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const res = await assetsAPI.register({ ...form, tail_number: form.tail_number.trim() });
      setDone(`Registered ${res?.data?.tail_number || form.tail_number.trim().toUpperCase()}.`);
      setForm(EMPTY);
      onRegistered?.(res?.data);
    } catch (err) {
      setError(failureText(err));
    } finally {
      setSaving(false);
    }
  };

  if (!open) {
    return (
      <div>
        <Button variant="outline" size="sm" onClick={() => setOpen(true)}>Register aircraft</Button>
        {done && <p role="status" className="mt-2 text-sm text-green-700 dark:text-green-400">{done}</p>}
      </div>
    );
  }

  return (
    <form onSubmit={submit} noValidate aria-label="Register aircraft" className="halite-card space-y-4 p-5">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <label className="halite-label">Tail number (required)
          <input className="halite-input mt-1.5 font-mono uppercase" placeholder="e.g. N813SK" value={form.tail_number} onChange={set('tail_number')} />
        </label>
        <label className="halite-label">Make
          <input className="halite-input mt-1.5" placeholder="e.g. BOEING" value={form.make} onChange={set('make')} />
        </label>
        <label className="halite-label">Model
          <input className="halite-input mt-1.5" placeholder="e.g. 737-823" value={form.model} onChange={set('model')} />
        </label>
        <label className="halite-label">Serial number
          <input className="halite-input mt-1.5 font-mono" placeholder="e.g. 31079" value={form.serial_number} onChange={set('serial_number')} />
        </label>
      </div>
      {error && <p role="alert" className="text-sm text-red-700 dark:text-red-400">{error}</p>}
      {done && <p role="status" className="text-sm text-green-700 dark:text-green-400">{done}</p>}
      <div className="flex gap-2">
        <Button type="submit" size="sm" loading={saving}>Register</Button>
        <Button variant="ghost" size="sm" onClick={() => { setOpen(false); setError(null); }}>Close</Button>
      </div>
    </form>
  );
}
