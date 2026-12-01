import { Button } from '../../../components/ui';

// Note box plus Accept and Reject. With no stored prior there is nothing to accept, so Accept is
// not offered. Neither action deletes the record.
export default function DecisionPanel({ canAdjudicate, role, hasPrior, decision, noteRef, onAccept }) {
  const { note, setNote, pending, submit } = decision;
  if (!canAdjudicate) {
    return (
      <p className="rounded-md border border-theme p-3 text-xs text-secondary">
        Signed in as <span className="font-mono text-primary">{role || 'technician'}</span>. Supervisor or
        administrator access is required to accept or reject.
      </p>
    );
  }
  return (
    <div className="border-t border-theme pt-4">
      <textarea
        ref={noteRef}
        aria-label="Review note"
        className="halite-input mb-3 w-full text-sm"
        rows={2}
        placeholder="Add a review note (required for rejection)..."
        value={note}
        onChange={(event) => setNote(event.target.value)}
      />
      <div className="flex gap-3">
        {hasPrior && (
          <Button className="flex-1" onClick={onAccept} disabled={Boolean(pending)}>
            {pending === 'accept' ? 'Accepting…' : 'Accept'}
          </Button>
        )}
        <Button variant="outline" className="flex-1" onClick={() => submit('reject')} disabled={Boolean(pending)}>
          {pending === 'reject' ? 'Rejecting…' : 'Reject'}
        </Button>
      </div>
    </div>
  );
}
