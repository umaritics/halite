import { useMemo, useRef, useState } from 'react';
import { Button, ConfirmDialog, EmptyState, ErrorCard, PageHeader, Skeleton } from '../../components/ui';
import { useAuth } from '../../context/AuthContext';
import DecisionPanel from './workbench/DecisionPanel';
import ItemList from './workbench/ItemList';
import { Assessment, ReportCard } from './workbench/ReportCard';
import useReviewDecision from './useReviewDecision';
import useWorkbenchQueue from './useWorkbenchQueue';

const TYPING = new Set(['INPUT', 'TEXTAREA', 'SELECT']);

function useWorkbenchKeys({ queue, canAdjudicate, hasPrior, noteRef, askAccept }) {
  return (event) => {
    const typing = TYPING.has(event.target?.tagName) || event.target?.isContentEditable;
    if (event.altKey && !event.ctrlKey && !event.metaKey) {
      if (!canAdjudicate) return;
      if (event.code === 'KeyA' && hasPrior) {
        event.preventDefault();
        askAccept();
      } else if (event.code === 'KeyR') {
        event.preventDefault();
        noteRef.current?.focus();
      }
      return;
    }
    if (typing || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key === 'j' || event.key === 'ArrowDown') {
      event.preventDefault();
      queue.move(1);
    } else if (event.key === 'k' || event.key === 'ArrowUp') {
      event.preventDefault();
      queue.move(-1);
    }
  };
}

function Toast({ message, detail }) {
  if (!message) return null;
  return (
    <div role="status" className="mb-4 rounded-lg bg-accent px-4 py-2 text-center text-sm font-medium text-white dark:text-black">
      {message}
      {detail && <span className="block text-xs font-normal">{detail}</span>}
    </div>
  );
}

function Detail({ item, decision, canAdjudicate, role, noteRef, onAccept }) {
  const hasPrior = Boolean(item.prior);
  const changed = (item.changed_fields || []).map((change) => change.field);
  return (
    <div className="space-y-4">
      {decision.error && (
        <div role="alert" className="rounded border border-red-500/30 bg-red-500/10 px-4 py-2 text-sm text-red-700 dark:text-red-400">
          {decision.error}
        </div>
      )}
      <div className="grid gap-4 xl:grid-cols-2">
        <ReportCard title="NEW REPORT" report={item} changed={changed} against={item.prior} testId="new-report" />
        {hasPrior ? (
          <ReportCard title="STORED PRIOR" report={item.prior} changed={changed} testId="prior-report" />
        ) : (
          <section className="halite-card p-4" aria-label="Stored prior">
            <span className="eyebrow mb-3 block">STORED PRIOR</span>
            <p className="text-sm text-secondary">
              No stored prior for this record, so there is nothing to accept. You can reject it with a note.
            </p>
          </section>
        )}
      </div>
      <Assessment item={item} />
      <DecisionPanel
        canAdjudicate={canAdjudicate} role={role} hasPrior={hasPrior}
        decision={decision} noteRef={noteRef} onAccept={onAccept}
      />
    </div>
  );
}

export default function ReviewWorkbench() {
  const { hasRole, user } = useAuth();
  const queue = useWorkbenchQueue();
  const decision = useReviewDecision(queue.selected, queue.remove);
  const [confirming, setConfirming] = useState(false);
  const [changedOnly, setChangedOnly] = useState(false);
  const noteRef = useRef(null);
  const canAdjudicate = hasRole('supervisor', 'admin');

  const visibleItems = useMemo(
    () => (changedOnly ? queue.items.filter((it) => (it.changed_fields || []).length > 0) : queue.items),
    [changedOnly, queue.items],
  );
  const selected = visibleItems.find((it) => it.record_id === queue.selectedId) || visibleItems[0] || null;

  const onKeyDown = useWorkbenchKeys({
    queue, canAdjudicate, hasPrior: Boolean(selected?.prior), noteRef, askAccept: () => setConfirming(true),
  });
  const confirmAccept = async () => {
    await decision.submit('accept');
    setConfirming(false);
  };

  let body;
  if (queue.loading) {
    body = <div><p className="mb-3 text-sm text-secondary">Loading the review queue...</p><Skeleton variant="card" lines={4} /></div>;
  } else if (queue.error) {
    body = <ErrorCard message={`Could not load the review queue. ${queue.error.message}`} onRetry={queue.reload} />;
  } else if (queue.items.length === 0) {
    body = (
      <>
        <Toast message={decision.toast} detail={decision.confirmation} />
        <EmptyState title="Nothing awaiting review" body="No analysed record is waiting for a person. Records that were never analysed do not appear here." />
      </>
    );
  } else {
    body = (
      <div
        className="grid gap-6 lg:h-full lg:grid-cols-[320px_1fr] lg:overflow-hidden"
        role="region"
        aria-label="Review workbench"
        onKeyDown={onKeyDown}
      >
        <div className="min-h-0 lg:overflow-y-auto lg:pr-1">
          {queue.items.some((it) => (it.changed_fields || []).length > 0) && (
            <div className="mb-3">
              <Button
                size="sm"
                variant={changedOnly ? 'primary' : 'outline'}
                aria-pressed={changedOnly}
                onClick={() => setChangedOnly((v) => !v)}
              >
                Component changed
              </Button>
            </div>
          )}
          <ItemList
            items={visibleItems} total={queue.total} hasMore={queue.hasMore} loadingMore={queue.loadingMore}
            moreError={queue.moreError} selectedId={selected?.record_id ?? null} onSelect={queue.select} onLoadMore={queue.loadMore}
          />
        </div>
        <div className="min-h-0 lg:overflow-y-auto lg:pr-1">
          <p className="mb-3 text-xs text-secondary">
            Keys while focus is in the workbench: j / k or the arrow keys move; Alt+A accepts (asks to confirm); Alt+R opens the note to reject.
          </p>
          <Toast message={decision.toast} detail={decision.confirmation} />
          {selected ? (
            <Detail
              item={selected} decision={decision} canAdjudicate={canAdjudicate} role={user?.role}
              noteRef={noteRef} onAccept={() => decision.submit('accept')}
            />
          ) : (
            <EmptyState title="No items match filter" body="Turn off Component changed filter to see the remaining queue." />
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col">
      <div className="px-6 pt-4">
        <PageHeader title="Review workbench" description="Records awaiting review, most uncertain first" />
      </div>
      <div className="min-h-0 flex-1 overflow-y-auto p-6 lg:overflow-hidden">{body}</div>
      <ConfirmDialog
        open={confirming} title="Accept this record?" confirmLabel="Accept" loading={Boolean(decision.pending)}
        onConfirm={confirmAccept} onCancel={() => setConfirming(false)}
      >
        Accepting marks the record as reviewed and accepted. It does not delete anything.
      </ConfirmDialog>
    </div>
  );
}
