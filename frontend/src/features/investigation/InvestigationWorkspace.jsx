import { memo, useCallback, useEffect, useRef, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import { ArrowLeftIcon, PaperAirplaneIcon, PrinterIcon, SparklesIcon } from '@heroicons/react/24/outline';
import ThemeToggle from '../../components/ThemeToggle';
import { Badge, Skeleton } from '../../components/ui';
import { useAuth } from '../../context/AuthContext';
import { sessionsAPI } from './api';
import CloseSessionDialog from './CloseSessionDialog';
import { BeliefBars, DecisionBadge, GroundedReply, QuestionCard } from './DecisionView';
import { ErrorCard, investigationError } from './feedback';
import SavedEvidencePanel, { TurnDeltaStrip } from './LiveRankingPanel';
import { clearLegacyInvestigations } from './privacy';
import {
  clearQueryCache,
  deleteCached,
  invalidateScopePrefix,
  userScopeKey,
} from './queryCache';
import { SHOWCASE_SCENARIOS, starterPromptsForTail } from './scenarios';

// Isolating composer draft state avoids re-rendering chat history, Recharts
// donut charts, and saved evidence panels on every keystroke.
const ObservationComposer = memo(function ObservationComposer({
  pending,
  needsReload,
  draftSeed,
  lastTurnText,
  instantMode,
  onToggleInstantMode,
  onReload,
  onSendText,
}) {
  const [text, setText] = useState('');
  const [elapsed, setElapsed] = useState(0);
  const prevSeedNonce = useRef(0);
  const prevLastTurnText = useRef(lastTurnText);

  useEffect(() => {
    if (draftSeed?.nonce && draftSeed.nonce !== prevSeedNonce.current) {
      prevSeedNonce.current = draftSeed.nonce;
      setText(draftSeed.text || '');
    }
  }, [draftSeed]);

  useEffect(() => {
    if (lastTurnText !== prevLastTurnText.current) {
      prevLastTurnText.current = lastTurnText;
      if (lastTurnText && text.trim() && lastTurnText === text.trim()) {
        setText('');
      }
    }
  }, [lastTurnText, text]);

  useEffect(() => {
    if (!pending) {
      setElapsed(0);
      return undefined;
    }
    const started = Date.now();
    const timer = setInterval(() => {
      setElapsed(Math.max(1, Math.round((Date.now() - started) / 1000)));
    }, 1000);
    return () => clearInterval(timer);
  }, [pending]);

  const submit = async () => {
    const trimmed = text.trim();
    if (!trimmed || pending || needsReload) return;
    const sent = await onSendText(trimmed);
    if (sent) setText('');
  };

  return (
    <div className="shrink-0 border-t border-theme bg-page px-4 py-3 sm:px-6">
      <form
        onSubmit={(event) => {
          event.preventDefault();
          submit();
        }}
      >
        <label htmlFor="investigation-message" className="sr-only">
          Symptom, observation or check result
        </label>
        <div className="rounded-2xl border border-theme bg-surface p-2.5 transition focus-within:border-accent">
          <textarea
            id="investigation-message"
            rows={2}
            maxLength={4000}
            placeholder="Message Halite with a symptom, observation, or completed check…"
            value={text}
            disabled={pending}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey) {
                event.preventDefault();
                submit();
              }
            }}
            onChange={(event) => setText(event.target.value)}
            className="w-full resize-none bg-transparent px-1.5 py-1 text-sm text-primary placeholder:text-secondary focus:outline-none disabled:opacity-55"
          />
          <div className="mt-1.5 flex flex-wrap items-center justify-between gap-3 border-t border-theme/60 pt-2">
            <div className="flex flex-wrap items-center gap-3">
              <span className="font-mono text-[11px] text-secondary">
                {text.length}/4000 · Enter to send
              </span>
              <label className="inline-flex cursor-pointer items-center gap-1.5 text-[11px] text-secondary">
                <input
                  type="checkbox"
                  className="halite-checkbox h-3.5 w-3.5"
                  checked={instantMode}
                  disabled={pending}
                  onChange={(e) => onToggleInstantMode(e.target.checked)}
                />
                <span>Instant graph mode (&lt;500 ms)</span>
              </label>
            </div>
            <button
              className="halite-btn-primary px-3.5 py-1.5 text-xs disabled:opacity-50"
              disabled={!text.trim() || pending || needsReload}
            >
              <PaperAirplaneIcon className="h-3.5 w-3.5" aria-hidden="true" />
              {pending ? (elapsed > 0 ? `Saving turn… (${elapsed}s)` : 'Saving turn…') : 'Send observation'}
            </button>
          </div>
        </div>
        {needsReload && (
          <div role="status" className="mt-2 flex flex-wrap items-center gap-2 text-xs text-amber-700 dark:text-amber-400">
            <span>Reload the saved investigation before sending another observation.</span>
            <button
              type="button"
              onClick={onReload}
              className="rounded border border-amber-500/40 px-2 py-0.5 font-medium hover:bg-amber-500/10"
            >
              Reload now
            </button>
          </div>
        )}
        {pending && (
          <p role="status" className="mt-2 text-xs text-secondary">
            The server is processing and saving this turn. Keep this page open.
          </p>
        )}
      </form>
      <p className="mt-2 text-[11px] text-secondary">
        Decision support only. Approved maintenance documentation and qualified personnel remain authoritative.
      </p>
    </div>
  );
});

function Workspace({ sessionId, user }) {
  const location = useLocation();
  const showcaseScenario = location.state?.showcaseScenario || null;
  const scope = userScopeKey(user);
  const [session, setSession] = useState(null);
  const [loading, setLoading] = useState(true);
  const [pending, setPending] = useState(false);
  const [needsReload, setNeedsReload] = useState(false);
  const chatEndRef = useRef(null);
  const [error, setError] = useState(null);
  const [draftSeed, setDraftSeed] = useState(() =>
    showcaseScenario?.symptom ? { text: showcaseScenario.symptom, nonce: 1 } : { text: '', nonce: 0 },
  );
  const [instantMode, setInstantMode] = useState(() => Boolean(location.state?.instantMode));
  const [closeOpen, setCloseOpen] = useState(false);
  const [closeError, setCloseError] = useState(null);
  const [selectedTurnId, setSelectedTurnId] = useState(null);
  const [highlighted, setHighlighted] = useState(null);
  const [sourceSelection, setSourceSelection] = useState(null);
  const [reload, setReload] = useState(0);
  const alive = useRef(true);

  useEffect(() => {
    alive.current = true;
    clearLegacyInvestigations();
    const abort = new AbortController();
    setLoading(true);
    setError(null);
    setSession(null);
    setSelectedTurnId(null);
    setHighlighted(null);
    setNeedsReload(false);
    setSourceSelection(null);
    sessionsAPI
      .get(sessionId, abort.signal)
      .then(({ data }) => {
        if (!abort.signal.aborted) {
          setSession(data);
        }
      })
      .catch((err) => {
        if (!abort.signal.aborted) setError(investigationError(err));
      })
      .finally(() => {
        if (!abort.signal.aborted) setLoading(false);
      });
    return () => {
      alive.current = false;
      abort.abort();
      clearLegacyInvestigations();
    };
  }, [sessionId, reload]);

  const turns = session?.turns || [];
  const latest = turns.at(-1)?.response;
  const selectedIndex = turns.findIndex((turn) => turn.id === selectedTurnId);
  const resolvedIndex = selectedIndex >= 0 ? selectedIndex : turns.length - 1;
  const selectedTurn = resolvedIndex >= 0 ? turns[resolvedIndex] : null;
  const previousTurn = resolvedIndex > 0 ? turns[resolvedIndex - 1] : null;
  const selectedResponse = selectedTurn?.response;
  const canWrite = Boolean(session?.can_write && session?.status === 'open' && session?.user_id === user.id);

  const starterPrompts = starterPromptsForTail(session?.asset_tail);
  const matchingScenario =
    showcaseScenario ||
    SHOWCASE_SCENARIOS.find(
      (s) => s.tail.toUpperCase() === (session?.asset_tail || '').trim().toUpperCase(),
    );

  useEffect(() => {
    if (turns.length > 0 && typeof chatEndRef.current?.scrollIntoView === 'function') {
      chatEndRef.current.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }
  }, [turns.length]);

  const submitTurn = useCallback(
    async ({ answer = null, messageText = '' }) => {
      const text = answer ? `Answer to ${answer.attribute}: ${answer.value}` : messageText.trim();
      if (!text || pending || needsReload || !canWrite) return false;
      setPending(true);
      setError(null);
      try {
        const { data } = await sessionsAPI.turn(sessionId, {
          message: text,
          ...(answer ? { answer } : {}),
          ...(instantMode ? { skip_llm: true } : {}),
        });
        if (!alive.current) return false;
        setSession((previous) => ({
          ...previous,
          turn_count: data.turn_index,
          turns: [
            ...previous.turns,
            { id: data.turn_id, idx: data.turn_index, user_text: text, response: data },
          ],
        }));
        invalidateScopePrefix(scope, 'home:');
        deleteCached(scope, 'sessions:summary');
        setSelectedTurnId(data.turn_id);
        setHighlighted(null);
        setSourceSelection(null);
        return true;
      } catch (err) {
        if (alive.current) {
          setError(investigationError(err));
          setNeedsReload(!err?.response || err.response.status === 409 || err.response.status >= 500);
        }
        return false;
      } finally {
        if (alive.current) setPending(false);
      }
    },
    [canWrite, instantMode, needsReload, pending, scope, sessionId],
  );

  const sendAnswer = useCallback((answer) => submitTurn({ answer }), [submitTurn]);
  const sendText = useCallback((messageText) => submitTurn({ messageText }), [submitTurn]);

  const handleHighlight = useCallback((id) => {
    setHighlighted(id);
    setSourceSelection(null);
  }, []);

  async function close(outcome) {
    if (!canWrite || pending || needsReload) return;
    setPending(true);
    setCloseError(null);
    try {
      const { data } = await sessionsAPI.close(sessionId, outcome);
      if (!alive.current) return;
      setSession((previous) => ({ ...previous, ...data, can_write: false }));
      invalidateScopePrefix(scope, 'home:');
      deleteCached(scope, 'sessions:summary');
      setCloseOpen(false);
    } catch (err) {
      if (alive.current) {
        if (!err?.response || err.response.status === 409 || err.response.status >= 500) {
          setError(investigationError(err));
          setNeedsReload(true);
          setCloseOpen(false);
        } else {
          setCloseError(investigationError(err));
        }
      }
    } finally {
      if (alive.current) setPending(false);
    }
  }

  async function printReport() {
    const popup = window.open('', '_blank');
    if (!popup) {
      setError('Your browser blocked the report window. Allow pop-ups for Halite, then try again.');
      return;
    }
    popup.opener = null;
    popup.document.body.textContent = 'Loading investigation report…';
    try {
      const { data } = await sessionsAPI.report(sessionId);
      if (!alive.current) {
        popup.close();
        return;
      }
      popup.document.open();
      popup.document.write(data);
      popup.document.close();
      popup.focus();
      popup.print();
    } catch (err) {
      popup.close();
      if (alive.current) setError(investigationError(err));
    }
  }

  if (loading) {
    return (
      <div className="mx-auto max-w-6xl space-y-4 p-6">
        <p role="status" className="text-secondary">
          Loading saved investigation…
        </p>
        <Skeleton variant="card" lines={5} />
      </div>
    );
  }

  return (
    <div className="flex h-full flex-col overflow-y-auto lg:overflow-hidden">
      {/* Compact studio top bar */}
      <header className="shrink-0 border-b border-theme bg-page px-4 py-3 sm:px-6">
        <div className="mx-auto flex max-w-[98rem] flex-wrap items-center justify-between gap-3">
          <div className="min-w-0 space-y-1">
            <Link
              className="inline-flex items-center gap-1.5 text-xs font-medium text-accent hover:underline"
              to="/app/investigations"
            >
              <ArrowLeftIcon className="h-3.5 w-3.5" aria-hidden="true" />
              Back to investigations
            </Link>
            {session ? (
              <div className="flex flex-wrap items-center gap-2.5">
                <h1 className="min-w-0 max-w-full break-words font-brand text-lg text-primary sm:text-xl">
                  {session.title}
                </h1>
                <Badge tone={session.status === 'closed' ? 'success' : 'accent'}>
                  {session.status}
                </Badge>
                <span className="rounded border border-theme px-2 py-0.5 font-mono text-xs text-secondary">
                  {session.asset_tail || 'All fleet'}
                </span>
                <span className="text-xs text-secondary">
                  {session.turn_count} {session.turn_count === 1 ? 'turn' : 'turns'}
                </span>
              </div>
            ) : (
              <h1 className="font-brand text-lg text-primary sm:text-xl">Investigation</h1>
            )}
          </div>

          <div className="flex shrink-0 flex-wrap items-center gap-2">
            {session && canWrite && (
              <button
                type="button"
                className="halite-btn-outline px-3 py-1.5 text-xs disabled:opacity-50"
                disabled={pending || needsReload}
                onClick={() => setCloseOpen(true)}
              >
                Close investigation
              </button>
            )}
            {session?.status === 'closed' && (
              <button
                type="button"
                className="halite-btn-outline px-3 py-1.5 text-xs"
                onClick={printReport}
              >
                <PrinterIcon className="h-4 w-4" aria-hidden="true" />
                Print investigation report
              </button>
            )}
            <ThemeToggle />
          </div>
        </div>

        {(error || (session && !canWrite) || session?.status === 'closed') && (
          <div className="mx-auto mt-3 max-w-[98rem] space-y-2">
            <ErrorCard
              message={error}
              retryLabel="Reload saved investigation"
              onRetry={() => setReload((n) => n + 1)}
            />
            {session && !canWrite && (
              <p role="status" className="rounded-lg border border-theme bg-surface/60 px-3 py-2 text-xs text-secondary">
                {session.status === 'closed'
                  ? 'Closed investigation — read only.'
                  : 'Supervisor view — only the owner can change this investigation.'}
              </p>
            )}
            {session?.status === 'closed' && (
              <section
                className="rounded-xl border border-emerald-500/40 bg-emerald-500/5 px-4 py-3"
                aria-label="Recorded outcome"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="font-brand text-sm text-primary">Recorded outcome</h2>
                  <div className="flex flex-wrap gap-2">
                    {session.outcome_part && <Badge tone="success">Part: {session.outcome_part}</Badge>}
                    {session.outcome_jasc && <Badge tone="neutral">JASC {session.outcome_jasc}</Badge>}
                  </div>
                </div>
                {session.outcome_part && (
                  <p className="mt-1 text-xs text-primary">
                    Part: {session.outcome_part}
                    {session.outcome_jasc ? ` · JASC ${session.outcome_jasc}` : ''}
                  </p>
                )}
                <p className="mt-1 whitespace-pre-wrap text-xs text-secondary">{session.outcome_note}</p>
              </section>
            )}
          </div>
        )}
      </header>

      {session && (
        <div className="mx-auto flex w-full max-w-[98rem] flex-1 flex-col lg:grid lg:min-h-0 lg:grid-cols-12 lg:overflow-hidden">
          {/* Left: ChatGPT / Gemini conversational thread + sticky bottom composer */}
          <div className="flex min-w-0 flex-col lg:col-span-7 lg:h-full lg:min-h-0">
            <div className="flex-1 space-y-6 px-4 py-5 sm:px-6 lg:overflow-y-auto">
              {!turns.length && (
                <div className="mx-auto max-w-xl py-8 text-center">
                  <div className="mx-auto flex h-11 w-11 items-center justify-center rounded-2xl bg-accent/15 text-accent">
                    <SparklesIcon className="h-6 w-6" aria-hidden="true" />
                  </div>
                  <h2 className="mt-4 font-brand text-xl text-primary">
                    Start this fault investigation
                  </h2>
                  <p className="mt-2 text-sm leading-relaxed text-secondary">
                    Describe the symptom or what you have observed to begin. Halite ranks candidate
                    components, computes relative support, and verifies every sentence against FAA records.
                  </p>
                  {canWrite && (
                    <div className="mt-5 flex flex-wrap justify-center gap-2">
                      {starterPrompts.map((sample) => (
                        <button
                          key={sample}
                          type="button"
                          onClick={() =>
                            setDraftSeed((prev) => ({ text: sample, nonce: prev.nonce + 1 }))
                          }
                          className="rounded-xl border border-theme bg-surface/60 px-3 py-2 text-left text-xs text-primary transition hover:border-accent"
                        >
                          {sample}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              )}

              <ol aria-label="Investigation conversation" className="space-y-6">
                {turns.map((turn) => {
                  const isSelectedTurn = selectedTurn?.id === turn.id;
                  return (
                    <li key={turn.id} className="space-y-4">
                      {/* Technician message bubble (right-aligned) */}
                      <div className="flex justify-end">
                        <div className="max-w-[85%] space-y-1">
                          <div className="flex items-center justify-end gap-2 text-[11px] text-secondary">
                            <span>You · Turn {turn.idx}</span>
                          </div>
                          <div className="rounded-2xl rounded-br-sm border border-accent/35 bg-accent/10 px-4 py-3 text-sm leading-relaxed text-primary">
                            <p className="whitespace-pre-wrap break-words">{turn.user_text}</p>
                          </div>
                        </div>
                      </div>

                      {/* Halite assistant turn (left-aligned conversational prose) */}
                      <div className="flex items-start gap-3">
                        <div
                          aria-hidden="true"
                          className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-accent/40 bg-accent/15 font-brand text-xs text-accent"
                        >
                          H
                        </div>

                        <div className="min-w-0 flex-1 space-y-2.5">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="font-brand text-sm text-primary">Halite</span>
                              <span className="font-mono text-[11px] text-secondary">
                                Turn {turn.idx}
                              </span>
                              {turn.response?.ranker_mode && (
                                <span className="rounded border border-theme px-1.5 py-0.5 font-mono text-[10px] text-secondary">
                                  {turn.response.ranker_mode}
                                </span>
                              )}
                            </div>

                            <button
                              type="button"
                              aria-pressed={isSelectedTurn}
                              onClick={() => {
                                setSelectedTurnId(turn.id);
                                setHighlighted(null);
                                setSourceSelection(null);
                              }}
                              className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition ${
                                isSelectedTurn
                                  ? 'border-accent bg-accent/15 text-accent-ink dark:text-accent'
                                  : 'border-theme text-secondary hover:border-accent hover:text-accent-ink dark:hover:text-accent'
                              }`}
                            >
                              View evidence for turn {turn.idx}
                            </button>
                          </div>

                          <DecisionBadge response={turn.response} />

                          {turn.response.llm_status === 'unavailable' && (
                            <p role="status" className="text-xs text-amber-700 dark:text-amber-400">
                              Model unavailable · deterministic explanation
                            </p>
                          )}

                          <GroundedReply
                            reply={turn.response.reply}
                            grounding={turn.response.grounding}
                            onCitationFocus={(id) => {
                              if (!id) return;
                              setSelectedTurnId(turn.id);
                              setHighlighted(id);
                            }}
                            onSentenceFocus={(id, sentence) => {
                              if (!id) return;
                              setSourceSelection({ turnId: turn.id, recordId: id, sentence });
                            }}
                          />

                          {(turn.response.warnings || []).length > 0 && (
                            <details className="rounded-lg border border-theme/70 px-3 py-1.5">
                              <summary className="cursor-pointer text-[11px] text-secondary hover:text-primary">
                                Turn notices ({turn.response.warnings.length})
                              </summary>
                              <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-secondary">
                                {turn.response.warnings.map((notice, i) => (
                                  <li key={i}>{notice}</li>
                                ))}
                              </ul>
                            </details>
                          )}
                        </div>
                      </div>
                    </li>
                  );
                })}
              </ol>

              {latest?.question && canWrite && (
                <QuestionCard
                  key={latest.turn_id}
                  question={latest.question}
                  disabled={pending || needsReload}
                  onAnswer={sendAnswer}
                />
              )}

              {canWrite && matchingScenario && turns.length > 0 && turns.length < 3 && (
                <div className="rounded-xl border border-theme bg-surface/70 p-3">
                  <p className="eyebrow">Demo follow-up observations ({matchingScenario.tail})</p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    {matchingScenario.followUps.map((followUp) => (
                      <button
                        key={followUp}
                        type="button"
                        disabled={pending || needsReload}
                        onClick={() =>
                          setDraftSeed((prev) => ({ text: followUp, nonce: prev.nonce + 1 }))
                        }
                        className="rounded-lg border border-theme bg-surface px-2.5 py-1.5 text-left text-xs text-primary transition hover:border-accent disabled:opacity-50"
                      >
                        {followUp}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div ref={chatEndRef} />
            </div>

            {canWrite && (
              <ObservationComposer
                pending={pending}
                needsReload={needsReload}
                draftSeed={draftSeed}
                lastTurnText={turns.at(-1)?.user_text || ''}
                instantMode={instantMode}
                onToggleInstantMode={setInstantMode}
                onReload={() => setReload((n) => n + 1)}
                onSendText={sendText}
              />
            )}

            {!canWrite && (
              <p className="shrink-0 border-t border-theme px-6 py-3 text-[11px] text-secondary">
                Decision support only. Approved maintenance documentation and qualified personnel remain authoritative.
              </p>
            )}
          </div>

          {/* Right: Live Intelligence & Evidence Studio */}
          <aside className="min-w-0 space-y-4 border-t border-theme bg-surface/25 p-4 sm:p-5 lg:col-span-5 lg:h-full lg:overflow-y-auto lg:border-l lg:border-t-0">
            <div className="halite-card flex flex-wrap items-center justify-between gap-2 px-4 py-2.5">
              <p className="text-xs font-medium text-secondary">
                {selectedTurn ? `Saved snapshot from turn ${selectedTurn.idx}` : 'No saved turn yet'}
              </p>
              {turns.length > 1 && (
                <div className="flex flex-wrap gap-1">
                  {turns.map((turn) => (
                    <button
                      key={turn.id}
                      type="button"
                      aria-pressed={selectedTurn?.id === turn.id}
                      aria-label={`Inspect turn ${turn.idx} snapshot`}
                      onClick={() => {
                        setSelectedTurnId(turn.id);
                        setHighlighted(null);
                        setSourceSelection(null);
                      }}
                      className={`rounded-md px-2 py-0.5 font-mono text-xs transition ${
                        selectedTurn?.id === turn.id
                          ? 'bg-accent font-semibold text-white dark:text-black'
                          : 'border border-theme text-secondary hover:text-primary'
                      }`}
                    >
                      T{turn.idx}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {selectedTurn && (
              <TurnDeltaStrip currentTurn={selectedTurn} previousTurn={previousTurn} />
            )}

            <BeliefBars
              beliefs={selectedResponse?.beliefs}
              previousBeliefs={previousTurn?.response?.beliefs}
            />

            {selectedResponse?.case_state && (
              <section className="halite-card p-4 sm:p-5" aria-label="Reported case information">
                <h2 className="font-brand text-base text-primary">Case information</h2>
                <div className="mt-2.5 space-y-2.5">
                  {Object.entries(selectedResponse.case_state).map(
                    ([field, values]) =>
                      Array.isArray(values) &&
                      values.length > 0 && (
                        <div key={field}>
                          <h3 className="text-[10px] font-medium uppercase tracking-wider text-secondary">
                            {field.replaceAll('_', ' ')}
                          </h3>
                          <ul className="mt-1 flex flex-wrap gap-1.5 text-xs text-primary">
                            {values.map((value, i) => (
                              <li
                                key={i}
                                className="rounded-md border border-theme bg-page/40 px-2 py-0.5"
                              >
                                {value}
                              </li>
                            ))}
                          </ul>
                        </div>
                      ),
                  )}
                </div>
              </section>
            )}

            {selectedResponse && (
              <SavedEvidencePanel
                response={selectedResponse}
                highlighted={highlighted}
                onHighlight={handleHighlight}
                sourceSelection={sourceSelection?.turnId === selectedTurn?.id ? sourceSelection : null}
              />
            )}
          </aside>
        </div>
      )}

      {closeOpen && (
        <CloseSessionDialog
          pending={pending}
          onCancel={() => setCloseOpen(false)}
          onSubmit={close}
          error={closeError}
          suggestedParts={(latest?.ranked_checks || [])
            .slice(0, 3)
            .map((check) => check.part_name)
            .filter(Boolean)}
        />
      )}
    </div>
  );
}

export default function InvestigationWorkspace({ sessionId: suppliedId }) {
  const { user } = useAuth();
  const { id } = useParams();
  const sessionId = suppliedId || id;
  useEffect(() => {
    if (!user) clearQueryCache();
  }, [user]);
  if (!user) return <p className="p-6 text-primary">Sign in to view this investigation.</p>;
  return <Workspace key={`${user.id}:${user.organization_id}:${sessionId}`} user={user} sessionId={sessionId} />;
}
