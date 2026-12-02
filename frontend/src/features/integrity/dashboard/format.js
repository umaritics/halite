import { decimal, percentage } from '../../../components/ui/ResearchChart';

export { decimal, percentage };

export const SELECTION_STAGE = 'selection year, not a test result';
export const UNKNOWN_COUNT = 'unknown number of';

const finite = (value) => typeof value === 'number' && Number.isFinite(value);

export function stageFor(calibration) {
  return calibration.test_result ? 'held-out test result' : SELECTION_STAGE;
}

// "0.052 (95% interval 0.031 to 0.078)" from a { value, low, high } block, copied as sent.
export function withInterval(metric, format = decimal) {
  if (!metric || !finite(metric.value)) return 'Undefined';
  const range = finite(metric.low) && finite(metric.high)
    ? `95% interval ${format(metric.low)} to ${format(metric.high)}` : '95% interval undefined';
  return `${format(metric.value)} (${range})`;
}

export const count = (value) => (finite(value) ? value.toLocaleString('en-US') : 'Undefined');

export function statByLabel(summary, label) {
  return (summary?.stats || []).find((stat) => stat.label === label) || null;
}

export function dataNote(calibration) {
  const parts = [`${calibration.year} data`, calibration.masking ? `${calibration.masking} masking` : null,
    calibration.prompt_version ? `prompt ${calibration.prompt_version}` : null];
  return parts.filter(Boolean).join(', ');
}
