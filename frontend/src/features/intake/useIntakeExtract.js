import { useCallback, useState } from 'react';
import { intakeAPI } from './api';
import { describeLoadError } from '../../utils/loadError';

// The twelve corpus fields in form order, with the key the create call expects for those it stores.
export const INTAKE_FIELDS = [
  { name: 'RegistryNNumber', label: 'Tail number', send: 'tail_number', required: true },
  { name: 'DifficultyDate', label: 'Difficulty date', send: 'date', required: true },
  { name: 'PartName', label: 'Part name', send: 'part_name', required: true },
  { name: 'PartCondition', label: 'Condition', send: 'condition' },
  { name: 'PartLocation', label: 'Location', send: 'location' },
  { name: 'JASCCode', label: 'JASC code', send: 'jasc_code' },
  { name: 'Discrepancy', label: 'Discrepancy', send: 'discrepancy', required: true, long: true },
  { name: 'OperatorControlNumber', label: 'Operator control number' },
  { name: 'SubmissionDate', label: 'Submission date' },
  { name: 'AircraftMake', label: 'Aircraft make' },
  { name: 'AircraftModel', label: 'Aircraft model' },
  { name: 'AircraftSerialNumber', label: 'Aircraft serial number' },
];

// Only fields with a `send` key reach the existing create call; the rest are shown and not sent.
export function buildCreatePayload(values) {
  const payload = {};
  for (const field of INTAKE_FIELDS) {
    if (field.send) payload[field.send] = (values[field.name] ?? '').trim();
  }
  return payload;
}

export default function useIntakeExtract() {
  const [phase, setPhase] = useState('idle'); // idle | extracting | ready
  const [extractError, setExtractError] = useState(null);
  const [fields, setFields] = useState(null); // server statuses, kept as extracted
  const [values, setValues] = useState({});
  const [meta, setMeta] = useState(null);
  const [confirming, setConfirming] = useState(false);
  const [confirmError, setConfirmError] = useState(null);
  const [created, setCreated] = useState(null);

  const extract = useCallback(async ({ text, file }) => {
    const body = new FormData();
    if (file) body.append('file', file);
    else body.append('text', text);
    setPhase('extracting');
    setExtractError(null);
    setCreated(null);
    setConfirmError(null);
    try {
      const { data } = await intakeAPI.extract(body);
      setFields(data.fields);
      setValues(Object.fromEntries(INTAKE_FIELDS.map((f) => [f.name, data.fields?.[f.name]?.value ?? ''])));
      setMeta({ source: data.source, truncated: Boolean(data.truncated) });
      setPhase('ready');
    } catch (err) {
      setExtractError(describeLoadError(err).message);
      setPhase('idle');
    }
  }, []);

  const setValue = useCallback((name, value) => setValues((prev) => ({ ...prev, [name]: value })), []);

  // The screen changes only after the server answers.
  const confirm = useCallback(async () => {
    setConfirming(true);
    setConfirmError(null);
    try {
      const { data } = await intakeAPI.submitRecord(buildCreatePayload(values));
      setCreated(data);
    } catch (err) {
      setConfirmError(describeLoadError(err).message);
    } finally {
      setConfirming(false);
    }
  }, [values]);

  const reset = useCallback(() => {
    setPhase('idle');
    setFields(null);
    setValues({});
    setCreated(null);
    setConfirmError(null);
    setExtractError(null);
  }, []);

  return { phase, extractError, fields, values, meta, confirming, confirmError, created, extract, setValue, confirm, reset };
}
