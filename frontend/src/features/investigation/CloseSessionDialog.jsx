import { useEffect, useRef, useState } from 'react';

export default function CloseSessionDialog({ pending, onCancel, onSubmit, error, suggestedParts = [] }) {
  const [note, setNote] = useState('');
  const [part, setPart] = useState('');
  const [jasc, setJasc] = useState('');
  const dialog = useRef(null);

  useEffect(() => {
    const node = dialog.current;
    if (node?.showModal) node.showModal();
    else node?.setAttribute('open', '');
    return () => node?.close?.();
  }, []);

  const handleSubmit = (event) => {
    event.preventDefault();
    if (!note.trim()) return;
    onSubmit({
      outcome_note: note.trim(),
      outcome_part: part.trim() || null,
      outcome_jasc: jasc.trim() || null,
    });
  };

  return (
    <dialog
      ref={dialog}
      aria-labelledby="close-investigation-title"
      className="halite-card m-auto w-[min(92vw,38rem)] p-6 text-primary shadow-2xl backdrop:bg-black/70"
      onCancel={(event) => {
        event.preventDefault();
        if (!pending) onCancel();
      }}
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div className="border-b border-theme pb-3">
          <p className="eyebrow">Outcome capture</p>
          <h2 id="close-investigation-title" className="mt-1 font-brand text-xl text-primary">
            Close investigation
          </h2>
          <p className="mt-1.5 text-sm text-secondary">
            What did you find? This improves future rankings. The closed investigation will be read only.
          </p>
        </div>

        <fieldset disabled={pending} className="space-y-4">
          <label className="block">
            <span className="halite-label">Finding or outcome (required)</span>
            <textarea
              autoFocus
              required
              maxLength={4000}
              placeholder="Describe the verified fault, inspection result, and corrective action taken…"
              className="halite-input mt-1"
              value={note}
              onChange={(event) => setNote(event.target.value)}
            />
          </label>

          <div className="grid gap-3 sm:grid-cols-2">
            <label className="block">
              <span className="halite-label">Part found (optional)</span>
              <input
                maxLength={200}
                placeholder="e.g. PROXIMITY SENSOR"
                className="halite-input mt-1"
                value={part}
                onChange={(event) => setPart(event.target.value)}
              />
              {suggestedParts.length > 0 && (
                <div className="mt-1.5 flex flex-wrap gap-1.5" role="group" aria-label="Suggested candidate parts">
                  {suggestedParts.map((candidate) => (
                    <button
                      key={candidate}
                      type="button"
                      onClick={() => setPart(candidate)}
                      className={`rounded-md border px-2 py-0.5 text-[11px] font-medium transition ${
                        part === candidate
                          ? 'border-accent bg-accent/15 text-accent-ink dark:text-accent'
                          : 'border-theme bg-surface text-secondary hover:border-accent hover:text-primary'
                      }`}
                    >
                      {candidate}
                    </button>
                  ))}
                </div>
              )}
            </label>
            <label className="block">
              <span className="halite-label">JASC code (optional)</span>
              <input
                maxLength={20}
                placeholder="e.g. 3230"
                className="halite-input mt-1 font-mono"
                value={jasc}
                onChange={(event) => setJasc(event.target.value)}
              />
            </label>
          </div>

          {error && (
            <p role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-700 dark:text-red-400">
              {error}
            </p>
          )}

          <div className="flex flex-wrap justify-end gap-3 border-t border-theme pt-4">
            <button type="button" className="halite-btn-ghost px-4 py-2" onClick={onCancel}>
              Cancel
            </button>
            <button className="halite-btn-primary disabled:opacity-50" disabled={!note.trim() || pending}>
              {pending ? 'Saving outcome…' : 'Close with outcome'}
            </button>
          </div>
        </fieldset>
      </form>
    </dialog>
  );
}
