// Display helpers shared by the maintenance pages.

// Show a date, or say plainly that none was recorded. `new Date(undefined)` would
// otherwise render the literal text "Invalid Date" on screen.
export function formatDate(value) {
  if (!value) return 'Date not recorded';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? 'Date not recorded' : d.toLocaleDateString();
}

// Timestamp for ascending sort; records with no usable date sort after dated ones.
export function dateValue(value) {
  const t = value ? Date.parse(value) : NaN;
  return Number.isNaN(t) ? Number.POSITIVE_INFINITY : t;
}

// Compare timestamps with undated/invalid dates always placed LAST.
export function compareDateAsc(a, b) {
  const ta = a ? Date.parse(a) : NaN;
  const tb = b ? Date.parse(b) : NaN;
  const aValid = !Number.isNaN(ta);
  const bValid = !Number.isNaN(tb);
  if (!aValid && !bValid) return 0;
  if (!aValid) return 1;
  if (!bValid) return -1;
  return ta - tb;
}

export function compareDateDesc(a, b) {
  const ta = a ? Date.parse(a) : NaN;
  const tb = b ? Date.parse(b) : NaN;
  const aValid = !Number.isNaN(ta);
  const bValid = !Number.isNaN(tb);
  if (!aValid && !bValid) return 0;
  if (!aValid) return 1;
  if (!bValid) return -1;
  return tb - ta;
}

// Date and time, for audit trails where the time of day matters.
export function formatDateTime(value) {
  if (!value) return 'Date not recorded';
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? 'Date not recorded' : d.toLocaleString();
}
