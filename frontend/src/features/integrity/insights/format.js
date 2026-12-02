import { count } from '../dashboard/format';

export { count };

export const DESCRIPTIVE = 'Descriptive, not a prediction';
export const TOP_CHAPTERS = 15;

// "Descriptive, not a prediction · 2022-01-03 to 2024-12-30 · n=1,234 records", all from the response.
export function captionFor(data) {
  const { from, to } = data.date_range || {};
  const range = from && to ? `${from} to ${to}` : 'no dated records';
  return `${DESCRIPTIVE} · ${range} · n=${count(data.n_records)} records`;
}
