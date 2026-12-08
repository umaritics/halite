import { Link } from 'react-router-dom';
import { EmptyState, ErrorCard, PageHeader, Skeleton } from '../../components/ui';
import MethodMix from './dashboard/MethodMix';
import ReliabilitySection from './dashboard/ReliabilitySection';
import RiskCoverageSection from './dashboard/RiskCoverageSection';
import StatCounters from './dashboard/StatCounters';
import useIntegrityCalibration from './useIntegrityCalibration';
import useIntegritySummary from './useIntegritySummary';

const CALIBRATE_COMMAND = 'python -m integrity.calibrate';

function CalibrationBody({ state, summary }) {
  if (state.loading) return <Skeleton variant="card" lines={5} />;
  if (state.error) return <ErrorCard message={state.error.message} onRetry={state.reload} />;
  const calibration = state.data;
  if (!calibration || calibration.available === false) {
    return (
      <EmptyState
        title="Fitted confidence not computed yet"
        body={`No calibration result has been committed, so there is no reliability or risk-coverage view. Fit it from backend/ with ${CALIBRATE_COMMAND} (full command in backend/integrity/bench/README.md, section 6).`}
      />
    );
  }
  return (
    <div className="space-y-6">
      <ReliabilitySection calibration={calibration} />
      <RiskCoverageSection calibration={calibration} summary={summary} />
    </div>
  );
}

export default function IntegrityDashboard() {
  const summary = useIntegritySummary();
  const calibration = useIntegrityCalibration();
  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mx-auto max-w-7xl space-y-6">
        <PageHeader
          title="Record integrity"
          description="How service records get linked, and how far the fitted confidence can be trusted."
          actions={<Link to="/app/integrity/review" className="halite-btn-primary">Open review workbench</Link>}
        />
        {summary.loading && <Skeleton variant="card" lines={3} />}
        {summary.error && <ErrorCard message={summary.error.message} onRetry={summary.reload} />}
        {summary.data && (
          <>
            <StatCounters stats={summary.data.stats || []} />
            <MethodMix summary={summary.data} />
          </>
        )}
        <CalibrationBody state={calibration} summary={summary.data} />
      </div>
    </div>
  );
}
