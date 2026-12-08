import { Fragment, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowLeftIcon,
  ChevronDownIcon,
  ChevronUpIcon,
  MagnifyingGlassIcon,
  SparklesIcon,
} from '@heroicons/react/24/outline';
import { Badge, PageHeader } from '../../components/ui';
import { healthAPI } from '../../api/client';
import { useAuth } from '../../context/AuthContext';
import { describeDiagnosticError, extractExplanation, splitUnverified } from '../../utils/diagnostics';
import { sessionsAPI } from './api';
import { GroundedReply } from './DecisionView';
import SourceNarrative from './SourceNarrative';
import { SHOWCASE_SCENARIOS } from './scenarios';
import {
  clearQueryCache,
  dedupeInFlight,
  deleteCached,
  getCached,
  setCached,
  userScopeKey,
} from './queryCache';

const MAX_IDS_PER_CHECK = 5;
const ASSETS_TTL_MS = 120_000;

function QuickContents({ user }) {
  const alive = useRef(true);
  const dropdownRef = useRef(null);
  const navigate = useNavigate();
  const scope = userScopeKey(user);
  const warmAssets = getCached(scope, 'assets:200', ASSETS_TTL_MS);
  const [assets, setAssets] = useState(() => (warmAssets.hit ? warmAssets.value : []));
  const [assetError, setAssetError] = useState(null);
  const [assetSearch, setAssetSearch] = useState('');
  const [assetDropdownOpen, setAssetDropdownOpen] = useState(false);
  const [selectedAsset, setSelectedAsset] = useState(null);
  const [symptom, setSymptom] = useState('');
  const [instantMode, setInstantMode] = useState(false);
  const [chatLlmLive, setChatLlmLive] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.resolve(healthAPI?.check?.())
      .then((res) => {
        if (active) setChatLlmLive(res?.data?.chat_llm_mode === 'live');
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);
  const [result, setResult] = useState(null);
  const [groundingFocus, setGroundingFocus] = useState(null);
  const [groundingSentence, setGroundingSentence] = useState(null);
  const [submitted, setSubmitted] = useState(null);
  const [error, setError] = useState(null);
  const [rareExpanded, setRareExpanded] = useState(false);
  const [expandedIds, setExpandedIds] = useState({});

  useEffect(() => {
    alive.current = true;
    dedupeInFlight(scope, 'assets:200', () =>
      sessionsAPI.assets().then((res) => (Array.isArray(res.data) ? res.data : res.data?.items ?? [])),
    )
      .then((rows) => {
        if (!alive.current) return;
        setAssets(rows);
        setAssetError(null);
        setCached(scope, 'assets:200', rows);
      })
      .catch(() => {
        if (alive.current) {
          deleteCached(scope, 'assets:200');
          setAssets([]);
          setAssetError('Aircraft options could not be loaded. Reload this page to try again.');
        }
      });
    return () => {
      alive.current = false;
    };
  }, [scope]);

  useEffect(() => {
    if (!assetDropdownOpen) return undefined;
    const onPointerDown = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setAssetDropdownOpen(false);
      }
    };
    const onKeyDown = (event) => {
      if (event.key === 'Escape') setAssetDropdownOpen(false);
    };
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('keydown', onKeyDown);
    };
  }, [assetDropdownOpen]);

  const filteredAssets = useMemo(() => {
    const query = assetSearch.toLowerCase();
    return assets.filter((a) => (a.tail_number || '').toLowerCase().includes(query));
  }, [assets, assetSearch]);

  const handleCitationFocus = useCallback((id) => {
    if (id) setGroundingFocus(id);
  }, []);

  const handleSentenceFocus = useCallback((id, sentence) => {
    if (id) setGroundingSentence(sentence);
  }, []);

  const runDiagnostic = async (asset, symptomText, useInstant = instantMode) => {
    if (loading) return;
    setLoading(true);
    setResult(null);
    setGroundingFocus(null);
    setGroundingSentence(null);
    setError(null);
    setRareExpanded(false);
    setSubmitted({ asset, symptom: symptomText, instant: useInstant });
    setExpandedIds({});
    try {
      const res = useInstant
        ? await sessionsAPI.diagnose(asset.id, symptomText, { skip_llm: true })
        : await sessionsAPI.diagnose(asset.id, symptomText);
      if (alive.current) setResult(res.data);
    } catch (err) {
      if (alive.current) {
        setError(
          [401, 403].includes(err?.response?.status)
            ? {
                title: 'Sign in required',
                message: 'Please sign in again to access maintenance records.',
              }
            : describeDiagnosticError(err),
        );
      }
    } finally {
      if (alive.current) setLoading(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!selectedAsset || !symptom.trim()) return;
    runDiagnostic(selectedAsset, symptom.trim(), instantMode);
  };

  const handleRetry = () => {
    if (submitted) runDiagnostic(submitted.asset, submitted.symptom, submitted.instant);
  };

  const runShowcase = (scenario) => {
    if (loading) return;
    const useInstant = !chatLlmLive;
    setSymptom(scenario.symptom);
    setInstantMode(useInstant);
    const matched = assets.find(
      (a) => (a.tail_number || '').trim().toUpperCase() === scenario.tail.toUpperCase(),
    );
    if (matched) {
      setSelectedAsset(matched);
      setAssetDropdownOpen(false);
      runDiagnostic(matched, scenario.symptom, useInstant);
    } else if (selectedAsset) {
      runDiagnostic(selectedAsset, scenario.symptom, useInstant);
    } else {
      setAssetDropdownOpen(true);
    }
  };

  const handleClear = () => {
    setSymptom('');
    setResult(null);
    setGroundingFocus(null);
    setGroundingSentence(null);
    setError(null);
    setSubmitted(null);
    setRareExpanded(false);
  };

  const rankedChecks = result?.ranked_checks ?? [];
  const evidence = result?.evidence ?? [];
  const rareCases = result?.rare_cases ?? [];
  const insufficientEvidence = Boolean(result) && rankedChecks.length === 0 && evidence.length === 0;

  const explanation = result
    ? extractExplanation(result.explanation || result.fallback_explanation)
    : null;
  const warnings = result
    ? [...new Set([...(result.warnings ?? []), ...(explanation?.warnings ?? [])])]
    : [];
  const validIds = result?.citation_validation?.valid_ids ?? [];
  const invalidIds = result?.citation_validation?.invalid_ids ?? [];
  const citationsAllValid = result?.citation_validation?.all_valid;

  const evidenceById = Object.fromEntries(evidence.map((ev) => [ev.record_id, ev]));
  const groundingById = Object.fromEntries(
    (result?.grounding?.evidence ?? []).map((ev) => [ev.record_id, ev]),
  );
  const assetUuidFor = (ev) => assets.find((a) => a.tail_number === ev.asset_id)?.id || ev.asset_id;
  const openRecord = (ev) => {
    const assetUuid = assetUuidFor(ev);
    if (!assetUuid) return;
    navigate(`/app/asset-history/${assetUuid}#${ev.record_id}`);
  };
  const topScore = Math.max(...rankedChecks.map((c) => Number(c.score) || 0), 0.0001);

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mx-auto max-w-7xl space-y-6">
        <Link
          className="inline-flex items-center gap-1.5 text-sm text-accent-ink hover:underline dark:text-accent"
          to="/app/investigations"
        >
          <ArrowLeftIcon className="h-4 w-4" aria-hidden="true" />
          Back to investigations
        </Link>

        <PageHeader
          title="Quick diagnosis"
          description="Graph-grounded inspection order with fleet-wide evidence"
        />

        {assetError && (
          <p role="alert" className="halite-card border-red-500/40 p-4 text-sm text-primary">
            {assetError}
          </p>
        )}

        {result?.llm_status === 'unavailable' && (
          <p role="status" className="halite-card border-amber-500/40 bg-amber-500/5 p-4 text-sm text-primary">
            Model unavailable — the ranking and evidence remain available with a deterministic explanation.
          </p>
        )}

        <section
          aria-label="Showcase diagnostic presets"
          className="halite-card halite-tint-orange space-y-2.5 p-4"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <SparklesIcon className="h-4 w-4 text-accent" aria-hidden="true" />
              <p className="eyebrow">Live presentation presets (real FAA SDR fleet)</p>
            </div>
            <span className="text-xs text-secondary">
              {chatLlmLive
                ? 'Runs hybrid_v2 + Neo4j with live Gemini reasoning'
                : 'Runs hybrid_v2 + Neo4j Instant Graph Mode'}
            </span>
          </div>
          <div className="grid gap-2.5 md:grid-cols-3">
            {SHOWCASE_SCENARIOS.map((scenario) => (
              <button
                key={scenario.id}
                type="button"
                disabled={loading}
                onClick={() => runShowcase(scenario)}
                className="halite-card-interactive rounded-xl border border-theme bg-surface p-3 text-left transition hover:border-accent disabled:opacity-50"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-brand text-sm text-primary">{scenario.shortLabel}</span>
                  <Badge tone="accent">{scenario.badge}</Badge>
                </div>
                <p className="mt-1 line-clamp-2 text-[11px] text-secondary">{scenario.symptom}</p>
              </button>
            ))}
          </div>
        </section>

        <form onSubmit={handleSubmit} className="halite-card space-y-4 p-6">
          <div className="grid gap-4 lg:grid-cols-[20rem_minmax(0,1fr)]">
            <div className="relative" ref={dropdownRef}>
              <span id="asset-selector-label" className="eyebrow mb-1.5 block">
                Aircraft
              </span>
              <button
                type="button"
                id="asset-selector-btn"
                aria-describedby="asset-selector-label"
                aria-expanded={assetDropdownOpen}
                aria-haspopup="listbox"
                onClick={() => setAssetDropdownOpen((o) => !o)}
                className="halite-input flex w-full items-center justify-between text-left"
              >
                <span className={selectedAsset ? 'text-primary' : 'text-secondary'}>
                  {selectedAsset
                    ? `${selectedAsset.tail_number} (${selectedAsset.record_count} records)`
                    : 'Select aircraft…'}
                </span>
                {assetDropdownOpen ? (
                  <ChevronUpIcon className="h-4 w-4 text-secondary" aria-hidden="true" />
                ) : (
                  <ChevronDownIcon className="h-4 w-4 text-secondary" aria-hidden="true" />
                )}
              </button>
              {assetDropdownOpen && (
                <div className="absolute z-20 mt-1 w-full rounded-xl border border-theme bg-surface shadow-xl">
                  <div className="p-2">
                    <input
                      autoFocus
                      type="text"
                      aria-label="Filter aircraft by tail number"
                      placeholder="Search tail number…"
                      value={assetSearch}
                      onChange={(e) => setAssetSearch(e.target.value)}
                      className="halite-input w-full text-sm"
                    />
                  </div>
                  <ul role="listbox" className="max-h-52 divide-y divide-theme overflow-y-auto">
                    {filteredAssets.length === 0 ? (
                      <li className="px-4 py-2 text-sm text-secondary">No assets found</li>
                    ) : (
                      filteredAssets.map((a) => (
                        <li key={a.id}>
                          <button
                            type="button"
                            onClick={() => {
                              setSelectedAsset(a);
                              setAssetDropdownOpen(false);
                              setAssetSearch('');
                            }}
                            className={`w-full px-4 py-2 text-left text-sm transition hover:bg-accent/10 ${
                              selectedAsset?.id === a.id ? 'font-medium text-accent' : 'text-primary'
                            }`}
                          >
                            {a.tail_number}
                            <span className="ml-2 text-secondary">{a.record_count} records</span>
                          </button>
                        </li>
                      ))
                    )}
                  </ul>
                </div>
              )}
            </div>

            <div>
              <label htmlFor="symptom-input" className="eyebrow mb-1.5 block">
                Symptom
              </label>
              <textarea
                id="symptom-input"
                value={symptom}
                onChange={(e) => setSymptom(e.target.value)}
                rows={2}
                placeholder="e.g. slide light will not extinguish at door 1R"
                className="halite-input w-full resize-none"
              />
              {!selectedAsset && symptom.trim() && (
                <p className="mt-1 font-sans text-xs text-amber-700 dark:text-amber-400">
                  Select an aircraft to run the diagnostic.
                </p>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3 border-t border-theme pt-4">
            <button
              id="diagnose-submit-btn"
              type="submit"
              disabled={!selectedAsset || !symptom.trim() || loading}
              className="halite-btn-primary disabled:opacity-50"
            >
              {loading ? 'Analysing…' : 'Run diagnostic'}
            </button>
            <label className="inline-flex cursor-pointer items-center gap-1.5 text-xs text-secondary">
              <input
                type="checkbox"
                className="halite-checkbox"
                checked={instantMode}
                disabled={loading}
                onChange={(e) => setInstantMode(e.target.checked)}
              />
              <span>Instant graph mode (skip CPU LLM wait)</span>
            </label>
            {(symptom || result || error) && (
              <button
                id="diagnose-clear-btn"
                type="button"
                onClick={handleClear}
                disabled={loading}
                className="halite-btn-ghost px-4 py-2 text-sm disabled:opacity-50"
              >
                Clear
              </button>
            )}
          </div>
        </form>

        {error && !loading && (
          <div role="alert" className="halite-card border border-red-500/30 bg-red-500/5 p-5">
            <p className="font-sans text-sm font-medium text-red-700 dark:text-red-400">{error.title}</p>
            <p className="mt-1 font-sans text-sm text-red-800 dark:text-red-300">{error.message}</p>
            {error.detail && (
              <p className="mt-2 break-words font-mono text-xs text-secondary">Details: {error.detail}</p>
            )}
            {error.retryable && submitted && (
              <button
                id="diagnose-retry-btn"
                type="button"
                onClick={handleRetry}
                className="halite-btn-outline mt-3 text-sm"
              >
                Try again
              </button>
            )}
          </div>
        )}

        {loading && (
          <div role="status" className="halite-card p-10 text-center">
            <div
              aria-hidden="true"
              className="mx-auto h-8 w-8 animate-spin rounded-full border-2 border-accent border-t-transparent"
            />
            <p className="mt-3 font-sans text-sm text-secondary">
              Querying graph and fleet records…
            </p>
            <p className="mt-1 font-sans text-xs text-secondary">
              A fresh diagnosis calls the language model and may take several minutes. If it fails, the
              historical ranking remains available.
            </p>
          </div>
        )}

        {result && !loading && (
          <div className="space-y-5">
            {submitted && (
              <div className="halite-card flex flex-wrap items-center justify-between gap-3 px-5 py-3.5">
                <p className="font-sans text-xs text-secondary">
                  Diagnosis for{' '}
                  <span className="font-mono font-medium text-primary">{submitted.asset.tail_number}</span>
                  {' — '}&ldquo;{submitted.symptom}&rdquo;
                </p>
                <p className="font-sans text-xs text-secondary">
                  Answered from{' '}
                  <span className="font-medium text-accent">{result.context_size?.asset_records ?? 0}</span>{' '}
                  records on this asset and{' '}
                  <span className="font-medium text-accent">{result.context_size?.fleet_records ?? 0}</span>{' '}
                  fleet-wide matches across{' '}
                  <span className="font-medium text-accent">{result.context_size?.fleet_assets ?? 0}</span>{' '}
                  assets.
                  {typeof result.context_size?.wall_clock_s === 'number' &&
                    ` Server time ${result.context_size.wall_clock_s.toFixed(1)} s.`}
                </p>
              </div>
            )}

            {insufficientEvidence && (
              <div
                id="insufficient-evidence"
                role="status"
                className="halite-card border border-amber-500/30 bg-amber-500/5 p-5"
              >
                <p className="font-sans text-sm font-medium text-amber-700 dark:text-amber-400">
                  Insufficient evidence
                </p>
                <p className="mt-1 font-sans text-sm text-primary">
                  Halite found no supporting service records for this symptom, on this aircraft or across
                  the fleet, so it is not offering an inspection order. Try describing the symptom
                  differently, or choose another aircraft.
                </p>
              </div>
            )}

            {warnings.length > 0 && (
              <section
                id="diagnostic-warnings"
                role="status"
                className="halite-card border border-amber-500/30 bg-amber-500/5 p-4"
              >
                <h3 className="font-sans text-sm font-medium text-amber-700 dark:text-amber-400">Warnings</h3>
                <ul className="mt-2 list-disc space-y-1 pl-5 font-sans text-sm text-primary">
                  {warnings.map((w, i) => (
                    <li key={`${i}-${w}`}>{w}</li>
                  ))}
                </ul>
              </section>
            )}

            <div className="grid items-start gap-6 xl:grid-cols-12">
              <div className="space-y-5 xl:col-span-7">
                {!insufficientEvidence && (
                  <section className="halite-card p-6">
                    <div className="mb-4 flex items-center justify-between gap-2">
                      <h3 className="font-brand text-lg text-primary">Ranked Inspection Order</h3>
                      <Badge tone="neutral">{rankedChecks.length} candidates</Badge>
                    </div>
                    {rankedChecks.length === 0 ? (
                      <p className="font-sans text-sm text-secondary">No ranked components found.</p>
                    ) : (
                      <ol id="ranked-checks-list" className="space-y-4">
                        {rankedChecks.map((check, i) => {
                          const barPct = Math.max(4, Math.min(100, ((Number(check.score) || 0) / topScore) * 100));
                          return (
                            <li
                              key={`${check.part_name}-${i}`}
                              className="flex items-start gap-4 border-t border-theme pt-4 first:border-t-0 first:pt-0"
                            >
                              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent/15 text-sm font-bold text-accent">
                                {i + 1}
                              </span>
                              <div className="min-w-0 flex-1 space-y-1.5">
                                <div className="flex flex-wrap items-baseline justify-between gap-2">
                                  <div className="flex flex-wrap items-baseline gap-2.5">
                                    <span className="font-brand text-base text-primary">{check.part_name}</span>
                                    <span className="font-sans text-xs text-secondary">
                                      seen in {check.evidence_count} prior case
                                      {check.evidence_count !== 1 ? 's' : ''}
                                    </span>
                                  </div>
                                  {typeof check.score === 'number' && (
                                    <span
                                      className="font-mono text-xs text-secondary"
                                      title="Heuristic ordering weight from historical evidence. It is not a probability or calibrated confidence."
                                    >
                                      evidence score (heuristic) {check.score.toFixed(2)}
                                    </span>
                                  )}
                                </div>
                                {typeof check.score === 'number' && (
                                  <div className="h-1.5 overflow-hidden rounded-full bg-page" aria-hidden="true">
                                    <div
                                      className="h-full rounded-full bg-accent/80"
                                      style={{ width: `${barPct}%` }}
                                    />
                                  </div>
                                )}
                                <p className="font-sans text-xs text-secondary">
                                  sources: {(check.sources ?? []).join(', ') || 'n/a'}
                                </p>
                                {(check.evidence_record_ids ?? []).length > 0 && (
                                  <p className="font-sans text-xs text-secondary">
                                    records:{' '}
                                    {(expandedIds[i]
                                      ? check.evidence_record_ids
                                      : check.evidence_record_ids.slice(0, MAX_IDS_PER_CHECK)
                                    ).map((rid, k) => (
                                      <span key={rid}>
                                        {k > 0 && ', '}
                                        {evidenceById[rid] ? (
                                          <button
                                            type="button"
                                            className="font-mono text-accent-ink hover:underline dark:text-accent"
                                            onClick={() => handleCitationFocus(rid)}
                                          >
                                            {rid}
                                          </button>
                                        ) : (
                                          <span className="font-mono">{rid}</span>
                                        )}
                                      </span>
                                    ))}
                                    {check.evidence_record_ids.length > MAX_IDS_PER_CHECK && (
                                      <button
                                        type="button"
                                        className="ml-1.5 text-accent hover:underline"
                                        onClick={() => setExpandedIds((s) => ({ ...s, [i]: !s[i] }))}
                                      >
                                        {expandedIds[i]
                                          ? 'show fewer'
                                          : `+${check.evidence_record_ids.length - MAX_IDS_PER_CHECK} more`}
                                      </button>
                                    )}
                                  </p>
                                )}
                              </div>
                            </li>
                          );
                        })}
                      </ol>
                    )}
                  </section>
                )}

                {!insufficientEvidence && rankedChecks.length > 0 && !explanation?.text && (
                  <div
                    id="no-explanation"
                    role="status"
                    className="halite-card border border-amber-500/30 bg-amber-500/5 p-5"
                  >
                    <p className="font-sans text-sm font-medium text-amber-700 dark:text-amber-400">
                      No written explanation returned
                    </p>
                    <p className="mt-1 font-sans text-sm text-primary">
                      The language model did not return an explanation for this request, so no narrative
                      or citations are shown. The ranking above is computed from historical records
                      alone. Try again, or rephrase the symptom.
                    </p>
                  </div>
                )}

                {explanation?.text && (
                  <section className="halite-card p-6">
                    <h3 className="mb-3 font-brand text-lg text-primary">Analysis</h3>
                    {insufficientEvidence && (
                      <p id="unsupported-analysis" className="mb-2 font-sans text-xs text-amber-700 dark:text-amber-400">
                        No supporting records were found. The text below was returned by the model and is
                        not backed by retrieved evidence.
                      </p>
                    )}
                    {result.grounding?.sentences?.length ? (
                      <GroundedReply
                        reply={explanation.text}
                        grounding={result.grounding}
                        onCitationFocus={handleCitationFocus}
                        onSentenceFocus={handleSentenceFocus}
                      />
                    ) : (
                      <p className="whitespace-pre-wrap font-sans text-sm leading-relaxed text-primary">
                        {splitUnverified(explanation.text).map((seg, k) =>
                          seg.flagged ? (
                            <mark
                              key={k}
                              data-unverified="true"
                              className="rounded bg-amber-500/20 px-1 font-mono text-xs text-amber-800 dark:text-amber-400"
                            >
                              {seg.text}
                            </mark>
                          ) : (
                            <Fragment key={k}>{seg.text}</Fragment>
                          ),
                        )}
                      </p>
                    )}

                    {invalidIds.length > 0 ? (
                      <p className="mt-3 font-sans text-xs text-amber-700 dark:text-amber-400">
                        ⚠ {invalidIds.length} unverified ID(s) were flagged and marked [UNVERIFIED].
                      </p>
                    ) : citationsAllValid === false ? (
                      <p className="mt-3 font-sans text-xs text-amber-700 dark:text-amber-400">
                        ⚠ The citation check did not pass, so these references are not shown as verified.
                      </p>
                    ) : validIds.length > 0 ? (
                      <p id="citation-status" className="mt-3 font-sans text-xs text-secondary">
                        ✓ {validIds.length} cited record ID{validIds.length !== 1 ? 's' : ''} verified
                        against the graph. This confirms the records exist, not that every statement is
                        supported by them.
                      </p>
                    ) : null}
                  </section>
                )}
              </div>

              <div className="space-y-5 xl:col-span-5">
                {groundingFocus && (
                  <section aria-label="Cited report text" className="halite-card border-accent/50 p-5">
                    <div className="flex items-center justify-between gap-2">
                      <h4 className="break-all font-mono text-sm font-medium text-accent">
                        {groundingFocus}
                      </h4>
                      <button
                        type="button"
                        className="text-xs text-secondary hover:text-primary"
                        onClick={() => {
                          setGroundingFocus(null);
                          setGroundingSentence(null);
                        }}
                      >
                        Close cited report
                      </button>
                    </div>
                    <SourceNarrative
                      text={
                        groundingById[groundingFocus]?.text ||
                        evidenceById[groundingFocus]?.text ||
                        'This report narrative is absent from the saved explanation evidence.'
                      }
                      annotation={
                        groundingSentence?.candidates?.find(
                          (candidate) => candidate.record_id === groundingFocus,
                        )?.source_matches
                      }
                      selected={Boolean(groundingSentence)}
                    />
                  </section>
                )}

                {evidence.length > 0 && (
                  <section className="halite-card p-6">
                    <div className="mb-4 flex items-center justify-between gap-2">
                      <h3 className="font-brand text-lg text-primary">Evidence Records</h3>
                      <Badge tone="neutral">{evidence.length}</Badge>
                    </div>
                    <div id="evidence-cards" className="space-y-3">
                      {evidence.map((ev) => {
                        const snippet = ev.text || groundingById[ev.record_id]?.text;
                        return (
                          <div
                            key={ev.record_id}
                            className={`rounded-xl border p-3.5 transition ${
                              groundingFocus === ev.record_id
                                ? 'border-accent bg-accent/5'
                                : ev.is_superseded
                                  ? 'border-amber-500/30 bg-amber-500/5 opacity-85'
                                  : 'border-theme bg-surface'
                            }`}
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <button
                                type="button"
                                className="font-mono text-sm font-medium text-accent-ink hover:underline dark:text-accent"
                                onClick={() => handleCitationFocus(ev.record_id)}
                              >
                                {ev.record_id}
                              </button>
                              <div className="flex items-center gap-2">
                                {ev.is_superseded && <Badge tone="warning">superseded</Badge>}
                                {assetUuidFor(ev) && (
                                  <button
                                    type="button"
                                    className="text-xs font-medium text-secondary hover:text-accent hover:underline"
                                    onClick={() => openRecord(ev)}
                                  >
                                    Asset history →
                                  </button>
                                )}
                              </div>
                            </div>
                            <p className="mt-1 font-sans text-xs text-secondary">
                              {ev.asset_id} · {ev.occurred_at} · {ev.part_name}
                            </p>
                            {snippet && (
                              <p className="mt-1.5 line-clamp-2 font-sans text-xs leading-relaxed text-primary/90">
                                {snippet}
                              </p>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </section>
                )}

                {rareCases.length > 0 && (
                  <section className="halite-card overflow-hidden">
                    <button
                      id="rare-cases-toggle"
                      type="button"
                      aria-expanded={rareExpanded}
                      onClick={() => setRareExpanded((r) => !r)}
                      className="flex w-full items-center justify-between px-6 py-4 text-left transition hover:bg-accent/5"
                    >
                      <span className="font-brand text-primary">
                        Uncommon —{' '}
                        <span className="font-sans text-sm text-secondary">
                          {rareCases.length} occurrence{rareCases.length !== 1 ? 's' : ''} in the corpus
                        </span>
                      </span>
                      {rareExpanded ? (
                        <ChevronUpIcon className="h-4 w-4 text-secondary" aria-hidden="true" />
                      ) : (
                        <ChevronDownIcon className="h-4 w-4 text-secondary" aria-hidden="true" />
                      )}
                    </button>
                    {rareExpanded && (
                      <div className="space-y-3 border-t border-theme px-6 py-4">
                        {rareCases.map((rc) => (
                          <div key={rc.record_id} className="rounded-lg border border-accent/20 bg-accent/5 p-3">
                            <p className="font-mono text-sm font-medium text-accent">{rc.record_id}</p>
                            <p className="mt-1 font-sans text-xs text-secondary">
                              {rc.asset_id} · {rc.occurred_at} · {rc.part_name}
                            </p>
                            {rc.text && <p className="mt-1 font-sans text-xs text-primary">{rc.text}</p>}
                          </div>
                        ))}
                      </div>
                    )}
                  </section>
                )}
              </div>
            </div>

            <p id="safety-notice" className="px-1 font-sans text-xs text-secondary">
              Decision support only. This ranking reflects how often components appear in historical records,
              not a calibrated probability. Approved maintenance documentation and qualified personnel remain
              authoritative.
            </p>
          </div>
        )}

        {!result && !loading && !error && (
          <div className="halite-card p-12 text-center">
            <MagnifyingGlassIcon className="mx-auto h-12 w-12 text-accent/35" aria-hidden="true" />
            <h3 className="mt-4 font-brand text-lg text-primary">No diagnostic yet</h3>
            <p className="mx-auto mt-2 max-w-md font-sans text-sm text-secondary">
              Select an aircraft and describe the symptom to get a ranked inspection order backed by
              fleet-wide evidence from the graph.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

export default function QuickDiagnose() {
  const { user } = useAuth();
  useEffect(() => {
    if (!user) clearQueryCache();
  }, [user]);
  if (!user) return <p className="p-6 text-primary">Sign in to run a quick diagnosis.</p>;
  return <QuickContents key={`${user.id}:${user.organization_id}`} user={user} />;
}
