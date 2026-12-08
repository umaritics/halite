import { EmptyState, ErrorCard, PageHeader, Skeleton } from '../../components/ui';
import CorrectionCounters from './insights/CorrectionCounters';
import { ChapterChart, MonthChart } from './insights/Charts';
import { DESCRIPTIVE } from './insights/format';
import RepeatFaults from './insights/RepeatFaults';
import useFleetInsights from './useFleetInsights';

function Body({ state }) {
  if (state.loading) return <Skeleton variant="card" lines={6} />;
  if (state.error) return <ErrorCard message={state.error.message} onRetry={state.reload} />;
  const data = state.data;
  if (!data || data.n_records === 0) {
    return <EmptyState title="No service records yet" body="There is nothing to count until service records are ingested." />;
  }
  return (
    <div className="space-y-6">
      <MonthChart data={data} />
      <ChapterChart data={data} />
      <RepeatFaults data={data} />
      <CorrectionCounters data={data} />
    </div>
  );
}

export default function FleetInsights() {
  const state = useFleetInsights();
  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mx-auto max-w-7xl space-y-6">
        <PageHeader
          title="Fleet insights"
          description="Counts of past fault records across the fleet, read from the record graph."
        />
        <p role="note" className="halite-card halite-tint-sky p-3.5 text-sm text-primary">
          {DESCRIPTIVE}. These figures describe what was recorded; they do not forecast what will fail.
        </p>
        <Body state={state} />
      </div>
    </div>
  );
}
