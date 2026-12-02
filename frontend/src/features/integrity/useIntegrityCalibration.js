import { integrityAPI } from './api';
import useLoad from './useLoad';

const fetchCalibration = () => integrityAPI.calibration();

// GET /integrity/calibration: the committed result, or { available: false }.
export default function useIntegrityCalibration() {
  return useLoad(fetchCalibration);
}
