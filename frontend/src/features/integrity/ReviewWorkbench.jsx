import { useRef, useState } from 'react';
import { ConfirmDialog, EmptyState, ErrorCard, PageHeader, Skeleton } from '../../components/ui';
import { useAuth } from '../../context/AuthContext';
import DecisionPanel from './workbench/DecisionPanel';
import ItemList from './workbench/ItemList';
import { Assessment, ReportCard } from './workbench/ReportCard';
import useReviewDecision from './useReviewDecision';
import useWorkbenchQueue from './useWorkbenchQueue';

const TYPING = new Set(['INPUT', 'TEXTAREA', 'SELECT']);

// Navigation is a bare key only while focus is inside the workbench and not in a field. Accept
// and reject are Alt shortcuts (DEC-20261016: no bare-key shortcuts for them), and Alt+A still
// asks for confirmation.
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

function Toast({ message }) {
  if (!message) return null;
  return <div role="status" className="mb-4 rounded bg-accent px-4 py-2 text-center text-sm font-medium text-black">{message}</div>;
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
  const noteRef = useRef(null);
  const canAdjudicate = hasRole('supervisor', 'admin');
  const selected = queue.selected;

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
    body = <EmptyState title="Nothing awaiting review" body="No analysed record is waiting for a person. Records that were never analysed do not appear here." />;
  } else {
    body = (
      <div className="grid gap-6 lg:grid-cols-[320px_1fr]" role="region" aria-label="Review workbench" onKeyDown={onKeyDown}>
        <ItemList
          items={queue.items} total={queue.total} hasMore={queue.hasMore} loadingMore={queue.loadingMore}
          moreError={queue.moreError} selectedId={queue.selectedId} onSelect={queue.select} onLoadMore={queue.loadMore}
        />
        <div>
          <p className="mb-3 text-xs text-secondary">
            Keys while focus is in the workbench: j / k or the arrow keys move; Alt+A accepts (asks to confirm); Alt+R opens the note to reject.
          </p>
          <Toast message={decision.toast} />
          {selected && (
            <Detail
              item={selected} decision={decision} canAdjudicate={canAdjudicate} role={user?.role}
              noteRef={noteRef} onAccept={() => decision.submit('accept')}
            />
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
      <div className="min-h-0 flex-1 overflow-y-auto p-6">{body}</div>
      <ConfirmDialog
        open={confirming} title="Accept this record?" confirmLabel="Accept" loading={Boolean(decision.pending)}
        onConfirm={confirmAccept} onCancel={() => setConfirming(false)}
      >
        Accepting marks the record as reviewed and accepted. It does not delete anything.
      </ConfirmDialog>
    </div>
  );
}
