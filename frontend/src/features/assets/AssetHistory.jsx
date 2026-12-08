import React, { useEffect, useMemo, useState } from 'react';
import { useParams, useLocation, Link } from 'react-router-dom';
import { maintenanceAPI } from '../../api/client';
import StatusChip from '../../components/StatusChip';
import ConfidenceBar from '../../components/ConfidenceBar';
import { ArrowLeftIcon } from '@heroicons/react/24/outline';
import { formatDate, compareDateAsc } from '../../utils/format';
import { describeLoadError } from '../../utils/loadError';
import { Button, EmptyState, ErrorCard, Pagination, Skeleton } from '../../components/ui';
import ThemeToggle from '../../components/ThemeToggle';

const HISTORY_PAGE_SIZE = 20;

function recordIdFromHash(hash) {
  if (!hash || hash.length < 2) return '';
  try {
    return decodeURIComponent(hash.slice(1));
  } catch {
    return hash.slice(1);
  }
}

function BackLinks({ returnPath }) {
  return (
    <nav aria-label="Return navigation" className="mb-4 flex flex-wrap items-center gap-x-4 gap-y-2">
      {returnPath && (
        <Link to={returnPath} className="inline-flex items-center gap-2 font-sans text-sm font-medium text-accent-ink dark:text-accent hover:underline">
          <ArrowLeftIcon className="h-4 w-4" aria-hidden="true" /> Back to investigation
        </Link>
      )}
      <Link to="/app/assets" className={`inline-flex items-center gap-2 font-sans text-sm font-medium hover:underline ${returnPath ? 'text-secondary' : 'text-accent-ink dark:text-accent'}`}>
        {!returnPath && <ArrowLeftIcon className="h-4 w-4" aria-hidden="true" />} Back to Assets
      </Link>
    </nav>
  );
}

export default function AssetHistory() {
  const { assetId } = useParams();
  const location = useLocation();
  const { hash } = location;
  const fromInvestigation = location.state?.from === 'diagnostics'
    || location.state?.returnTo === '/app/investigations'
    || location.state?.returnTo === '/app/diagnostics';
  const returnPath = fromInvestigation
    ? (location.state?.returnTo || '/app/investigations')
    : null;
  const linkedRecordId = recordIdFromHash(hash);

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const [page, setPage] = useState(1);
  const [statusFilter, setStatusFilter] = useState('all');

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    maintenanceAPI.assetHistory(assetId)
      .then(res => { if (!cancelled) setData(res.data); })
      .catch(err => {
        if (cancelled) return;
        console.error(err);
        setData(null);
        setError(describeLoadError(err));
      })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [assetId, attempt]);

  const records = useMemo(
    () => [...(data?.records ?? [])].sort((a, b) => compareDateAsc(a.occurred_at, b.occurred_at)),
    [data]
  );

  const filteredRecords = useMemo(() => {
    if (statusFilter === 'superseded') return records.filter((r) => r.status === 'superseded');
    if (statusFilter === 'active') return records.filter((r) => r.status !== 'superseded');
    return records;
  }, [records, statusFilter]);

  const firstSuperseded = useMemo(() => records.find((r) => r.status === 'superseded'), [records]);
  const linkedFound = Boolean(linkedRecordId) && records.some(r => r.record_id === linkedRecordId);

  useEffect(() => {
    if (!linkedFound) {
      setPage(1);
      return;
    }
    const idx = filteredRecords.findIndex(r => r.record_id === linkedRecordId);
    if (idx >= 0) {
      setPage(Math.floor(idx / HISTORY_PAGE_SIZE) + 1);
    }
  }, [linkedFound, linkedRecordId, filteredRecords]);

  const totalPages = Math.max(1, Math.ceil(filteredRecords.length / HISTORY_PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pagedRecords = useMemo(
    () => filteredRecords.slice((safePage - 1) * HISTORY_PAGE_SIZE, safePage * HISTORY_PAGE_SIZE),
    [filteredRecords, safePage],
  );

  useEffect(() => {
    if (loading || !linkedFound) return;
    const el = document.getElementById(`record-${linkedRecordId}`);
    if (el && typeof el.scrollIntoView === 'function') {
      el.scrollIntoView({ block: 'center' });
    }
  }, [loading, linkedFound, linkedRecordId, safePage]);

  if (loading) {
    return (
      <div className="flex h-full flex-col overflow-y-auto p-6">
        <div className="flex items-start justify-between gap-4">
          <BackLinks returnPath={returnPath} />
          <ThemeToggle />
        </div>
        <div role="status" aria-label="Loading service history" className="space-y-4">
          <Skeleton variant="card" lines={2} />
          <Skeleton variant="card" lines={2} />
          <Skeleton variant="card" lines={2} />
        </div>
      </div>
    );
  }

  if (error) {
    const notFound = error.kind === 'not-found';
    return (
      <div className="flex h-full flex-col overflow-y-auto p-6">
        <div className="flex items-start justify-between gap-4">
          <BackLinks returnPath={returnPath} />
          <ThemeToggle />
        </div>
        <div className="max-w-xl">
          <ErrorCard
            message={
              notFound
                ? 'Aircraft not found. No aircraft with this identifier exists in the loaded corpus. Go back and pick one from the list.'
                : `Could not load service history. ${error.message}`
            }
            onRetry={notFound ? undefined : () => setAttempt((n) => n + 1)}
          />
        </div>
      </div>
    );
  }

  if (records.length === 0) {
    return (
      <div className="flex h-full flex-col overflow-y-auto p-6">
        <div className="flex items-start justify-between gap-4">
          <BackLinks returnPath={returnPath} />
          <ThemeToggle />
        </div>
        <EmptyState title="No records for this asset yet." />
      </div>
    );
  }

  const tailNumber = records[0]?.asset_key || assetId;
  const supersededCount = records.filter((r) => r.status === 'superseded').length;

  return (
    <div className="flex h-full flex-col">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-theme bg-surface/50 px-6 py-4 dark:bg-transparent">
        <div>
          <BackLinks returnPath={returnPath} />
          <h1 className="font-brand text-2xl text-primary">{tailNumber}</h1>
          <p className="font-sans text-sm text-secondary">
            {data.count ?? records.length} service records
            {supersededCount > 0 ? ` · ${supersededCount} superseded` : ''}
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter timeline status">
            {[
              { id: 'all', label: `All (${records.length})` },
              { id: 'active', label: `Active (${records.length - supersededCount})` },
              { id: 'superseded', label: `Superseded (${supersededCount})` },
            ].map((pill) => (
              <Button
                key={pill.id}
                size="sm"
                variant={statusFilter === pill.id ? 'primary' : 'outline'}
                aria-pressed={statusFilter === pill.id}
                onClick={() => {
                  setStatusFilter(pill.id);
                  setPage(1);
                }}
              >
                {pill.label}
              </Button>
            ))}
          </div>
          {firstSuperseded && (
            <Button
              size="sm"
              variant="ghost"
              onClick={() => {
                setStatusFilter('all');
                const idx = records.findIndex((r) => r.record_id === firstSuperseded.record_id);
                if (idx >= 0) setPage(Math.floor(idx / HISTORY_PAGE_SIZE) + 1);
                setTimeout(() => {
                  document.getElementById(`record-${firstSuperseded.record_id}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' });
                }, 60);
              }}
            >
              Jump to superseded
            </Button>
          )}
          <ThemeToggle />
        </div>
      </header>

      {linkedRecordId && !linkedFound && (
        <div role="status" className="border-b border-amber-500/30 bg-amber-50/80 px-6 py-2 font-sans text-sm text-amber-800 dark:bg-amber-500/5 dark:text-amber-400">
          Record <span className="font-mono">{linkedRecordId}</span> is not part of this aircraft&apos;s history.
        </div>
      )}

      <div className="flex-1 overflow-y-auto p-6 relative">
        <div className="relative">
          <div className="absolute left-4 top-0 bottom-0 w-[2px] bg-accent/25 hidden sm:block"></div>
          <div className="space-y-6">
            {pagedRecords.map((rec) => {
            const isSuperseded = rec.status === 'superseded';
            const isLinked = linkedFound && rec.record_id === linkedRecordId;
            return (
              <div key={rec.id || rec.record_id} className="relative flex items-start gap-4 sm:pl-12">
                <div className="absolute left-3 -ml-[5px] mt-1.5 h-[10px] w-[10px] rounded-full bg-accent ring-4 ring-page hidden sm:block"></div>
                <div
                  id={`record-${rec.record_id}`}
                  data-linked={isLinked ? 'true' : undefined}
                  className={`halite-card p-4 flex-1 ${isSuperseded ? 'opacity-65' : ''} ${
                    isLinked ? 'ring-2 ring-accent' : ''
                  }`}
                >
                  <div className="flex justify-between items-start mb-2">
                    <span className="eyebrow">{formatDate(rec.occurred_at)}</span>
                    <div className="flex items-center gap-2">
                      {isLinked && (
                        <span className="rounded-full bg-accent px-2 py-0.5 text-xs font-medium text-white dark:text-black">
                          Linked record
                        </span>
                      )}
                      <StatusChip status={rec.status} analysisState={rec.analysis_state} legacyPlaceholder={rec.legacy_placeholder} />
                    </div>
                  </div>

                  {isSuperseded && rec.corrected_by && (
                    <div className="mb-3 rounded border border-accent/25 bg-accent/10 p-2 font-sans text-sm text-accent-ink dark:text-accent">
                      Corrected by{' '}
                      <Link className="font-mono underline" to={`#${encodeURIComponent(rec.corrected_by.record_id)}`}>
                        {rec.corrected_by.record_id}
                      </Link>
                      {` — component changed ${rec.part_name || 'Unknown'} → ${rec.corrected_by.part_name || 'Unknown'}`}
                    </div>
                  )}

                  <h4 className="font-sans text-base font-semibold text-primary mb-1">
                    {rec.part_name} {rec.part_condition ? `- ${rec.part_condition}` : ''} {rec.part_location ? `(${rec.part_location})` : ''}
                  </h4>
                  <p className="font-sans text-sm text-secondary whitespace-pre-wrap">
                    {rec.text}
                  </p>
                  {(rec.analysis_state || rec.confidence != null || rec.jasc_code || rec.source) && (
                    <div className="mt-3 flex flex-wrap items-center gap-x-6 gap-y-2 font-sans text-xs text-secondary">
                      <ConfidenceBar confidence={rec.confidence} analysisState={rec.analysis_state} classification={rec.classification_label} candidateCount={rec.candidate_count ?? rec.candidates_considered} status={rec.status} legacyPlaceholder={rec.legacy_placeholder} analysisMethod={rec.analysis_method} analysisPasses={rec.analysis_passes} voteAgreement={rec.analysis_vote_agreement} />
                      {rec.jasc_code && <span>JASC {rec.jasc_code}</span>}
                      {rec.source && <span>Source: {rec.source}</span>}
                    </div>
                  )}
                  {(rec.reviewed_by_name || rec.reviewed_by_email || rec.review_note) && (
                    <div className="mt-2 font-sans text-xs text-secondary">
                      {(rec.reviewed_by_name || rec.reviewed_by_email) && (
                        <span>
                          Reviewed by <span className="text-primary">{rec.reviewed_by_name || rec.reviewed_by_email}</span>
                          {rec.reviewed_at ? ` on ${formatDate(rec.reviewed_at)}` : ''}
                        </span>
                      )}
                      {rec.review_note && (
                        <span className="block text-secondary">Review note: {rec.review_note}</span>
                      )}
                    </div>
                  )}
                  <div className="mt-3 font-sans text-xs text-secondary font-mono">
                    ID: {rec.record_id}
                  </div>
                </div>
              </div>
            );
          })}
          </div>
        </div>
        <div className="mt-6">
          <Pagination
            page={safePage}
            pageSize={HISTORY_PAGE_SIZE}
            total={filteredRecords.length}
            onPageChange={setPage}
            itemLabel="records"
          />
        </div>
      </div>
    </div>
  );
}
