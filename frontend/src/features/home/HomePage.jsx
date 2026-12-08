import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BeakerIcon,
  ChartBarIcon,
  CircleStackIcon,
  Cog6ToothIcon,
  DocumentArrowUpIcon,
  InboxStackIcon,
  MagnifyingGlassCircleIcon,
  MagnifyingGlassIcon,
  UsersIcon,
  WrenchScrewdriverIcon,
} from '@heroicons/react/24/outline';
import api, { healthAPI } from '../../api/client';
import { Badge, PageHeader, Skeleton } from '../../components/ui';
import { useAuth } from '../../context/AuthContext';
import { evaluationAPI } from '../evaluation/api';
import { integrityAPI } from '../integrity/api';
import { sessionsAPI } from '../investigation/api';
import {
  clearQueryCache,
  deleteCached,
  getCached,
  invalidateScopePrefix,
  setCached,
  userScopeKey,
} from '../investigation/queryCache';
import {
  DashboardMotionStyles,
  DecisionResearchSpotlight,
  FleetTelemetrySection,
  IntegrityDonutCard,
  InvestigationSummaryRow,
  RetrievalBenchmarkVisual,
  SessionsDonutCard,
  SystemStatusStrip,
} from './DashboardWidgets';

const SUMMARY_PATHS = ['/retrieval/summary', '/integrity/summary', '/sessions/summary'];

const ROLE_META = {
  technician: {
    label: 'Technician workspace',
    badge: 'Technician',
    description:
      'Run evidence-grounded fault investigations, search historical fleet cases, and inspect aircraft histories.',
    secondaryAction: { label: 'Quick diagnosis', to: '/app/investigations/quick' },
    widgetOrder: ['Investigation sessions', 'Retrieval and ranking', 'Record integrity'],
    tasks: [
      {
        title: 'Investigate an active fault',
        detail: 'Start or resume a persisted session with belief bars, EIG follow-ups, and citations.',
        to: '/app/investigations',
        cta: 'Launch workspace',
        icon: MagnifyingGlassIcon,
      },
      {
        title: 'Search historical evidence',
        detail: 'Compare BM25, dense semantic, and hybrid RRF matches across fleet scopes.',
        to: '/app/search',
        cta: 'Search evidence',
        icon: MagnifyingGlassCircleIcon,
      },
      {
        title: 'Inspect fleet & aircraft timelines',
        detail: 'View aircraft service histories, JASC codes, and superseded report chains.',
        to: '/app/assets',
        cta: 'Browse assets',
        icon: WrenchScrewdriverIcon,
      },
      {
        title: 'Log a service discrepancy',
        detail: 'Submit a new maintenance record or upload FAA SDR CSV batches.',
        to: '/app/maintenance-ingest',
        cta: 'Open ingest',
        icon: DocumentArrowUpIcon,
      },
    ],
  },
  supervisor: {
    label: 'Supervisor command center',
    badge: 'Supervisor',
    description:
      'Adjudicate conflicting service reports, monitor calibrated confidence, and oversee team investigations.',
    primaryAction: { label: 'Open review workbench', to: '/app/integrity/review' },
    secondaryAction: { label: 'Integrity dashboard', to: '/app/integrity' },
    widgetOrder: ['Record integrity', 'Investigation sessions', 'Retrieval and ranking'],
    tasks: [
      {
        title: 'Adjudicate review queue',
        detail: 'Confirm or reject proposed SUPERSEDES links with signed reviewer notes.',
        to: '/app/integrity/review',
        cta: 'Open workbench',
        icon: InboxStackIcon,
      },
      {
        title: 'Monitor calibration & risk policy',
        detail: 'Inspect ECE, Brier scores, and threshold risk-coverage trade-offs.',
        to: '/app/integrity',
        cta: 'View integrity',
        icon: ChartBarIcon,
      },
      {
        title: 'Review team investigations',
        detail: 'Inspect open technician sessions across your organisation and recorded findings.',
        to: '/app/investigations',
        cta: 'Team sessions',
        icon: MagnifyingGlassIcon,
      },
      {
        title: 'Evaluate retrieval benchmarks',
        detail: 'Inspect held-out 2025 Suite B accuracy, RQ3 awareness, and case replay.',
        to: '/app/evaluation',
        cta: 'Open Evaluation Lab',
        icon: BeakerIcon,
      },
    ],
  },
  admin: {
    label: 'Administrator control center',
    badge: 'Administrator',
    description:
      'Manage workspace access and RBAC, verify live graph and LLM health, and oversee corpus operations.',
    primaryAction: { label: 'Team & Access', to: '/app/team' },
    secondaryAction: { label: 'System Settings', to: '/app/settings' },
    widgetOrder: ['Record integrity', 'Retrieval and ranking', 'Investigation sessions'],
    tasks: [
      {
        title: 'Manage members & invitations',
        detail: 'Issue single-use invite links, assign roles, and review the security audit log.',
        to: '/app/team',
        cta: 'Manage team',
        icon: UsersIcon,
      },
      {
        title: 'Inspect system health & runtime',
        detail: 'Verify live Neo4j connectivity, pinned LLM status, and deployed SHA.',
        to: '/app/settings',
        cta: 'Open settings',
        icon: Cog6ToothIcon,
      },
      {
        title: 'Server corpus ingest & graph',
        detail: 'Run server-side SDR corpus ingests and inspect the 3D maintenance graph.',
        to: '/app/maintenance-ingest',
        cta: 'Manage ingest',
        icon: CircleStackIcon,
      },
      {
        title: 'Review Evaluation Lab',
        detail: 'Audit committed Suite B 2025 benchmarks, NFR-02 latency, and RQ3 ablations.',
        to: '/app/evaluation',
        cta: 'Evaluation Lab',
        icon: BeakerIcon,
      },
    ],
  },
};

function orderWidgets(widgets, preferredOrder) {
  const rank = new Map(preferredOrder.map((title, idx) => [title.toLowerCase(), idx]));
  return [...widgets].sort((a, b) => {
    const ra = rank.get(String(a.title || '').toLowerCase()) ?? 99;
    const rb = rank.get(String(b.title || '').toLowerCase()) ?? 99;
    return ra - rb;
  });
}

function widgetFooterLink(widget) {
  const lower = String(widget.title || '').toLowerCase();
  if (lower.includes('integrity')) {
    return (
      <div className="mt-4 flex flex-wrap gap-x-4 gap-y-1 border-t border-theme pt-3 text-xs font-medium">
        <Link className="text-accent hover:underline" to={widget.link || '/app/integrity'}>
          Open record integrity →
        </Link>
        <Link className="text-secondary hover:text-primary hover:underline" to="/app/integrity/review">
          Review workbench
        </Link>
      </div>
    );
  }
  if (lower.includes('retrieval')) {
    return (
      <div className="mt-4 flex flex-wrap gap-x-4 gap-y-1 border-t border-theme pt-3 text-xs font-medium">
        <Link className="text-accent hover:underline" to={widget.link || '/app/search'}>
          Open evidence search →
        </Link>
        <Link className="text-secondary hover:text-primary hover:underline" to="/app/evaluation">
          Evaluation Lab
        </Link>
      </div>
    );
  }
  if (lower.includes('session')) {
    return (
      <div className="mt-4 flex flex-wrap gap-x-4 gap-y-1 border-t border-theme pt-3 text-xs font-medium">
        <Link className="text-accent hover:underline" to={widget.link || '/app/investigations'}>
          Open investigation sessions →
        </Link>
        <Link className="text-secondary hover:text-primary hover:underline" to="/app/investigations/experiments">
          How Halite decides
        </Link>
      </div>
    );
  }
  if (!widget.link) return null;
  return (
    <div className="mt-4 border-t border-theme pt-3 text-xs font-medium">
      <Link className="text-accent hover:underline" to={widget.link}>
        Open {lower} →
      </Link>
    </div>
  );
}

function safeCall(fn, ...args) {
  if (typeof fn !== 'function') return null;
  try {
    return Promise.resolve(fn(...args));
  } catch {
    return null;
  }
}

const SUMMARY_TTL_MS = 60_000;
const STATIC_TTL_MS = 300_000;

function HomeContents({ user }) {
  const role = ROLE_META[user?.role] ? user.role : 'technician';
  const meta = ROLE_META[role];
  const isSupervisorOrAdmin = role === 'supervisor' || role === 'admin';
  const scope = userScopeKey(user);

  const initialWidgets = getCached(scope, 'home:summary', SUMMARY_TTL_MS);
  const initialRecent = getCached(scope, 'home:recent', SUMMARY_TTL_MS);
  const initialTeamOpen = isSupervisorOrAdmin
    ? getCached(scope, 'home:teamOpen', SUMMARY_TTL_MS)
    : { hit: false, value: undefined };
  const initialEvalSummary = isSupervisorOrAdmin
    ? getCached(scope, 'home:evalSummary', STATIC_TTL_MS)
    : { hit: false, value: undefined };
  const initialEvalOverview = getCached(scope, 'home:evalOverview', STATIC_TTL_MS);
  const initialPublication = getCached(scope, 'home:experimentsSummary', STATIC_TTL_MS);
  const initialHealth = getCached(scope, 'home:health', SUMMARY_TTL_MS);

  const [widgets, setWidgets] = useState(() => (initialWidgets.hit ? initialWidgets.value : []));
  const [recent, setRecent] = useState(() => (initialRecent.hit ? initialRecent.value : []));
  const [teamOpen, setTeamOpen] = useState(() => (initialTeamOpen.hit ? initialTeamOpen.value : []));
  const [teamOpenLoading, setTeamOpenLoading] = useState(
    () => isSupervisorOrAdmin && !initialTeamOpen.hit,
  );
  const [teamOpenFailed, setTeamOpenFailed] = useState(false);
  const [evalSummary, setEvalSummary] = useState(() => (initialEvalSummary.hit ? initialEvalSummary.value : null));
  const [evalOverview, setEvalOverview] = useState(() => (initialEvalOverview.hit ? initialEvalOverview.value : null));
  const [publication, setPublication] = useState(() => (initialPublication.hit ? initialPublication.value : null));
  const [insights, setInsights] = useState(null);
  const [health, setHealth] = useState(() => (initialHealth.hit ? initialHealth.value : null));
  const [loading, setLoading] = useState(!initialWidgets.hit);
  const [allFailed, setAllFailed] = useState(false);
  const [recentFailed, setRecentFailed] = useState(false);
  const [recentLoading, setRecentLoading] = useState(!initialRecent.hit);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    const abort = new AbortController();
    const isExplicitReload = reload > 0;
    if (isExplicitReload) {
      invalidateScopePrefix(scope, 'home:');
      setLoading(true);
      setRecentLoading(true);
      setWidgets([]);
      setRecent([]);
      setTeamOpen([]);
      setEvalSummary(null);
      setEvalOverview(null);
      setPublication(null);
      setHealth(null);
    } else {
      const warmWidgets = getCached(scope, 'home:summary', SUMMARY_TTL_MS);
      const warmRecent = getCached(scope, 'home:recent', SUMMARY_TTL_MS);
      setLoading(!warmWidgets.hit);
      setRecentLoading(!warmRecent.hit);
      setTeamOpenLoading(isSupervisorOrAdmin && !getCached(scope, 'home:teamOpen', SUMMARY_TTL_MS).hit);
    }
    if (isExplicitReload) setTeamOpenLoading(isSupervisorOrAdmin);
    setAllFailed(false);
    setRecentFailed(false);
    setTeamOpenFailed(false);
    setInsights(null);

    Promise.allSettled(
      SUMMARY_PATHS.map((path) => api.get(path, { signal: abort.signal, timeout: 15000 })),
    )
      .then((results) => {
        if (abort.signal.aborted) return;
        const good = results
          .filter((result) => result.status === 'fulfilled' && result.value?.data)
          .map((result) => result.value.data);
        setWidgets(good);
        setAllFailed(good.length === 0);
        if (good.length > 0) setCached(scope, 'home:summary', good);
        else deleteCached(scope, 'home:summary');
      })
      .finally(() => {
        if (!abort.signal.aborted) setLoading(false);
      });

    const recentReq = safeCall(sessionsAPI?.list, { mine: true, limit: 6 }, abort.signal);
    if (recentReq) {
      recentReq
        .then((res) => {
          if (abort.signal.aborted) return;
          if (res?.data) {
            const items = res.data.items || [];
            setRecent(items);
            setCached(scope, 'home:recent', items);
          }
        })
        .catch(() => {
          if (!abort.signal.aborted) {
            deleteCached(scope, 'home:recent');
            setRecent([]);
            setRecentFailed(true);
          }
        })
        .finally(() => {
          if (!abort.signal.aborted) setRecentLoading(false);
        });
    } else {
      setRecentLoading(false);
    }

    if (isSupervisorOrAdmin) {
      const teamReq = safeCall(sessionsAPI?.list, { status: 'open', mine: false, limit: 6 }, abort.signal);
      if (teamReq) {
        teamReq
          .then((res) => {
            if (abort.signal.aborted) return;
            if (res?.data?.items) {
              setTeamOpen(res.data.items);
              setCached(scope, 'home:teamOpen', res.data.items);
            }
          })
          .catch(() => {
            if (!abort.signal.aborted) {
              deleteCached(scope, 'home:teamOpen');
              setTeamOpen([]);
              setTeamOpenFailed(true);
            }
          })
          .finally(() => {
            if (!abort.signal.aborted) setTeamOpenLoading(false);
          });
      } else {
        setTeamOpenLoading(false);
      }

      safeCall(evaluationAPI?.summary, abort.signal)
        ?.then((res) => {
          if (abort.signal.aborted) return;
          if (res?.data) {
            setEvalSummary(res.data);
            setCached(scope, 'home:evalSummary', res.data);
          }
        })
        .catch(() => {
          if (!abort.signal.aborted) {
            deleteCached(scope, 'home:evalSummary');
            setEvalSummary(null);
          }
        });
    } else {
      setTeamOpenLoading(false);
    }

    if (Object.prototype.hasOwnProperty.call(evaluationAPI || {}, 'overview')) {
      safeCall(evaluationAPI?.overview, abort.signal)
        ?.then((res) => {
          if (abort.signal.aborted) return;
          if (res?.data?.suite_b_test) {
            setEvalOverview(res.data);
            setCached(scope, 'home:evalOverview', res.data);
          }
        })
        .catch(() => {
          if (!abort.signal.aborted) {
            deleteCached(scope, 'home:evalOverview');
            setEvalOverview(null);
          }
        });
    }

    const expFn = Object.prototype.hasOwnProperty.call(sessionsAPI || {}, 'experimentsSummary')
      ? sessionsAPI.experimentsSummary
      : Object.prototype.hasOwnProperty.call(sessionsAPI || {}, 'experiments')
        ? sessionsAPI.experiments
        : null;
    if (expFn) {
      safeCall(expFn, abort.signal)
        ?.then((res) => {
          if (abort.signal.aborted) return;
          if (res?.data?.state === 'available') {
            setPublication(res.data);
            setCached(scope, 'home:experimentsSummary', res.data);
          }
        })
        .catch(() => {
          if (!abort.signal.aborted) {
            deleteCached(scope, 'home:experimentsSummary');
            setPublication(null);
          }
        });
    }

    safeCall(healthAPI?.check, { signal: abort.signal })
      ?.then((res) => {
        if (abort.signal.aborted) return;
        if (res?.data) {
          setHealth(res.data);
          setCached(scope, 'home:health', res.data);
        }
      })
      .catch(() => {
        if (!abort.signal.aborted) {
          deleteCached(scope, 'home:health');
          setHealth(null);
        }
      });

    if (Object.prototype.hasOwnProperty.call(integrityAPI || {}, 'insights')) {
      safeCall(integrityAPI?.insights)
        ?.then((res) => {
          if (!abort.signal.aborted && res?.data?.n_records > 0) setInsights(res.data);
        })
        .catch(() => {});
    }

    return () => abort.abort();
  }, [isSupervisorOrAdmin, reload, role, scope]);

  const orderedWidgets = useMemo(
    () => orderWidgets(widgets, meta.widgetOrder),
    [widgets, meta.widgetOrder],
  );

  const awaitingStat = useMemo(() => {
    const integrity = widgets.find((w) => String(w.title || '').toLowerCase().includes('integrity'));
    return (integrity?.stats || []).find((s) => String(s.label || '').toLowerCase().includes('awaiting'));
  }, [widgets]);

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <DashboardMotionStyles />
      <div className="mx-auto max-w-7xl space-y-6">
        <PageHeader title={meta.label} description={meta.description}>
          <Badge tone="accent">{meta.badge}</Badge>
          {meta.primaryAction ? (
            <>
              <Link className="halite-btn-outline" to="/app/investigations">
                Open investigations
              </Link>
              <Link className="halite-btn-primary" to={meta.primaryAction.to}>
                {meta.primaryAction.label}
              </Link>
            </>
          ) : (
            <>
              <Link className="halite-btn-outline" to={meta.secondaryAction.to}>
                {meta.secondaryAction.label}
              </Link>
              <Link className="halite-btn-primary" to="/app/investigations">
                Open investigations
              </Link>
            </>
          )}
        </PageHeader>

        {/* Executive Overview & Live Status Banner */}
        <section
          aria-label="Role overview"
          className="halite-dash-rise halite-card flex flex-col justify-between gap-4 border-l-[3px] border-l-accent p-5 lg:flex-row lg:items-center"
          style={{ '--halite-delay': '40ms' }}
        >
          <div className="min-w-0 space-y-2">
            <div className="flex flex-wrap items-center gap-2">
              <p className="eyebrow">Signed in · {meta.badge}</p>
              {user?.email && <span className="font-mono text-xs text-secondary">{user.email}</span>}
            </div>
            <h2 className="font-brand text-xl text-primary sm:text-2xl">
              {user?.full_name ? `Welcome, ${user.full_name}` : 'Maintenance intelligence overview'}
            </h2>
            <p className="max-w-2xl text-sm text-secondary">
              {role === 'supervisor' && awaitingStat
                ? `${awaitingStat.value} record${awaitingStat.value === 1 ? '' : 's'} currently awaiting human review.`
                : role === 'admin' && health
                  ? `Graph: ${health.graph_mode || 'unknown'} · LLM: ${health.llm_mode || 'unknown'} · ${health.maintenance_record_count ?? '—'} maintenance records`
                  : 'Every fault check and hypothesis traces back to stored FAA service records and verified human review status.'}
            </p>
            <SystemStatusStrip health={health} />
          </div>

          {evalSummary?.stats?.length > 0 && isSupervisorOrAdmin && (
            <div className="flex flex-wrap gap-2.5 lg:shrink-0">
              {evalSummary.stats.slice(0, 3).map((stat) => (
                <Link
                  key={stat.label}
                  to="/app/evaluation"
                  className="halite-card-interactive rounded-xl border border-theme px-3.5 py-2.5"
                >
                  <p className="text-[11px] uppercase tracking-wider text-secondary">{stat.label}</p>
                  <p className="font-brand text-lg tabular-nums text-accent">{stat.value}</p>
                  {stat.hint && <p className="mt-0.5 text-[11px] text-secondary">{stat.hint}</p>}
                </Link>
              ))}
            </div>
          )}
        </section>

        {/* Three-Vertical Live Summary Cards with Interactive Donuts & Benchmarks */}
        {loading && (
          <div className="space-y-2">
            <p className="text-sm text-secondary" role="status">Loading workspace summaries…</p>
            <div className="grid gap-4 lg:grid-cols-3">
              <Skeleton variant="card" lines={4} />
              <Skeleton variant="card" lines={4} />
              <Skeleton variant="card" lines={4} />
            </div>
          </div>
        )}

        {allFailed && (
          <div role="alert" className="halite-card border-red-500/40 p-5 text-sm text-primary">
            Workspace summaries are unavailable.
            <button
              type="button"
              className="halite-btn-outline ml-3"
              onClick={() => setReload((n) => n + 1)}
            >
              Try again
            </button>
          </div>
        )}

        {orderedWidgets.length > 0 && (
          <section
            aria-label="Workspace vertical summaries"
            className="halite-dash-rise grid items-stretch gap-4 lg:grid-cols-3"
            style={{ '--halite-delay': '100ms' }}
          >
            {orderedWidgets.map((widget) => {
              const lower = String(widget.title || '').toLowerCase();
              const isIntegrity = lower.includes('integrity');
              const isSessions = lower.includes('session');
              const isRetrieval = lower.includes('retrieval');
              const tintClass = isIntegrity
                ? 'halite-tint-orange'
                : isSessions
                  ? 'halite-tint-emerald'
                  : isRetrieval
                    ? 'halite-tint-sky'
                    : '';
              return (
                <article
                  key={widget.title}
                  className={`halite-card ${tintClass} halite-card-interactive flex min-w-0 flex-col justify-between p-5`}
                >
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <h2 className="font-brand text-lg text-primary">{widget.title}</h2>
                      <Badge tone={isIntegrity ? 'accent' : isSessions ? 'success' : 'neutral'}>
                        {isIntegrity ? 'Trust' : isSessions ? 'Decide' : isRetrieval ? 'Find' : 'Live'}
                      </Badge>
                    </div>
                    {(widget.stats || []).length === 0 ? (
                      <p className="mt-3 text-sm text-secondary">No summary data is available yet.</p>
                    ) : (
                      <dl className="mt-4 divide-y divide-theme">
                        {widget.stats.map((stat, idx) => (
                          <div
                            key={stat.label}
                            className="flex items-baseline justify-between gap-3 py-2 first:pt-0 last:pb-0"
                          >
                            <dt className="min-w-0">
                              <span className="text-sm text-secondary">{stat.label}</span>
                              {stat.hint && (
                                <span className="mt-0.5 block text-xs text-secondary/80">{stat.hint}</span>
                              )}
                            </dt>
                            <dd
                              className={`shrink-0 font-brand tabular-nums ${
                                idx === 0 ? 'text-2xl text-accent-ink dark:text-accent' : 'text-lg text-primary'
                              }`}
                            >
                              {stat.value}
                            </dd>
                          </div>
                        ))}
                      </dl>
                    )}

                    {isIntegrity && <IntegrityDonutCard stats={widget.stats} />}
                    {isSessions && <SessionsDonutCard stats={widget.stats} detail={widget.detail} />}
                    {isRetrieval && (
                      <RetrievalBenchmarkVisual widget={widget} evaluationOverview={evalOverview} />
                    )}
                  </div>

                  {widgetFooterLink(widget)}
                </article>
              );
            })}
          </section>
        )}

        {/* Decision Policy Benchmark Spotlight (when publication is available) */}
        <DecisionResearchSpotlight publication={publication} />

        {/* Descriptive Fleet Telemetry (monthly AreaChart, ATA chapters BarChart, recurring faults, correction donut) */}
        <FleetTelemetrySection insights={insights} />

        {/* Live Investigations & Role Activity Grid */}
        <div
          className="halite-dash-rise grid gap-4 lg:grid-cols-12"
          style={{ '--halite-delay': '220ms' }}
        >
          <section className="halite-card p-5 lg:col-span-7" aria-label="Recent investigations">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-theme pb-3">
              <div>
                <h2 className="font-brand text-lg text-primary">Recent investigations</h2>
                <p className="text-xs text-secondary">Your server-persisted diagnostic sessions</p>
              </div>
              <Link className="text-xs font-medium text-accent hover:underline" to="/app/investigations">
                View all →
              </Link>
            </div>
            {recentLoading ? (
              <div className="mt-4 space-y-2">
                <p className="text-sm text-secondary" role="status">Loading recent investigations…</p>
                <Skeleton variant="card" lines={3} />
              </div>
            ) : recentFailed ? (
              <div role="alert" className="mt-4 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-red-500/30 bg-red-500/5 p-3 text-sm text-primary">
                <span>Recent investigations could not be loaded.</span>
                <button
                  type="button"
                  onClick={() => setReload((n) => n + 1)}
                  className="halite-btn-outline text-xs"
                >
                  Try again
                </button>
              </div>
            ) : recent.length === 0 ? (
              <div className="mt-4 rounded-xl border border-dashed border-theme p-5 text-center">
                <p className="text-sm text-secondary">
                  No investigations yet. Start one to save your work.
                </p>
                <Link className="halite-btn-outline mt-3 text-xs" to="/app/investigations">
                  Start an investigation
                </Link>
              </div>
            ) : (
              <ul className="mt-3">
                {recent.map((item) => (
                  <InvestigationSummaryRow key={item.id} item={item} />
                ))}
              </ul>
            )}
          </section>

          <div className="space-y-4 lg:col-span-5">
            {role === 'admin' && health && (
              <section className="halite-card p-5" aria-label="Runtime health">
                <div className="flex items-center justify-between gap-2 border-b border-theme pb-3">
                  <h2 className="font-brand text-lg text-primary">Runtime health</h2>
                  <Link className="text-xs font-medium text-accent hover:underline" to="/app/settings">
                    Full diagnostics →
                  </Link>
                </div>
                <dl className="mt-4 grid gap-2.5 text-xs sm:grid-cols-2">
                  <div className="rounded-lg border border-theme p-3">
                    <dt className="text-secondary">Graph store</dt>
                    <dd className="mt-1 font-mono text-sm text-primary">{health.graph_mode || 'unknown'}</dd>
                  </div>
                  <div className="rounded-lg border border-theme p-3">
                    <dt className="text-secondary">Model mode</dt>
                    <dd className="mt-1 font-mono text-sm text-primary">{health.llm_mode || 'unknown'}</dd>
                  </div>
                  <div className="rounded-lg border border-theme p-3">
                    <dt className="text-secondary">Pinned model</dt>
                    <dd
                      className="mt-1 truncate font-mono text-sm text-primary"
                      title={
                        health.chat_llm_mode === 'live' && health.chat_llm_model
                          ? `${health.chat_llm_model} (chat) · ${health.model || 'local'} (conflicts)`
                          : health.model
                      }
                    >
                      {health.chat_llm_mode === 'live' && health.chat_llm_model
                        ? health.chat_llm_model
                        : (health.model || 'unknown')}
                    </dd>
                  </div>
                  <div className="rounded-lg border border-theme p-3">
                    <dt className="text-secondary">Identity store</dt>
                    <dd className="mt-1 font-mono text-sm text-primary">{health.auth_db_mode || 'unknown'}</dd>
                  </div>
                </dl>
              </section>
            )}

            {isSupervisorOrAdmin ? (
              <section className="halite-card p-5" aria-label="Open team investigations">
                <div className="flex items-center justify-between gap-2 border-b border-theme pb-3">
                  <div>
                    <h2 className="font-brand text-lg text-primary">Open team investigations</h2>
                    <p className="text-xs text-secondary">Read-only organisation oversight</p>
                  </div>
                  <Link className="text-xs font-medium text-accent hover:underline" to="/app/investigations">
                    Inspect queue →
                  </Link>
                </div>
                {teamOpenLoading ? (
                  <p role="status" className="mt-4 text-sm text-secondary">
                    Loading team investigations…
                  </p>
                ) : teamOpenFailed ? (
                  <p role="alert" className="mt-4 text-sm text-red-700 dark:text-red-400">
                    Open team investigations could not be loaded.
                  </p>
                ) : teamOpen.length === 0 ? (
                  <p className="mt-4 text-sm text-secondary">No open team investigations found.</p>
                ) : (
                  <ul className="mt-3">
                    {teamOpen.map((item) => (
                      <InvestigationSummaryRow key={item.id} item={item} />
                    ))}
                  </ul>
                )}
              </section>
            ) : (
              <section className="halite-card p-5" aria-label="Decision intelligence shortcuts">
                <div className="border-b border-theme pb-3">
                  <h2 className="font-brand text-lg text-primary">Diagnostic tools &amp; research</h2>
                  <p className="text-xs text-secondary">
                    How Halite ranks candidates, picks questions, and checks citations
                  </p>
                </div>
                <div className="mt-3 space-y-2.5">
                  <Link
                    to="/app/investigations/quick"
                    className="halite-card-interactive block rounded-xl border border-theme p-3.5"
                  >
                    <p className="font-brand text-sm text-primary">One-shot Quick diagnosis</p>
                    <p className="mt-1 text-xs text-secondary">
                      Instant ranked inspection order and grounded narrative with graceful model fallback.
                    </p>
                  </Link>
                  <Link
                    to="/app/investigations/experiments"
                    className="halite-card-interactive block rounded-xl border border-theme p-3.5"
                  >
                    <p className="font-brand text-sm text-primary">How Halite decides (2025 benchmark)</p>
                    <p className="mt-1 text-xs text-secondary">
                      Inspect frozen information-gain curves, abstention operating point, and ECE metrics.
                    </p>
                  </Link>
                  <Link
                    to="/app/graph"
                    className="halite-card-interactive block rounded-xl border border-theme p-3.5"
                  >
                    <p className="font-brand text-sm text-primary">Explore 3D Knowledge Graph</p>
                    <p className="mt-1 text-xs text-secondary">
                      Trace aircraft, component, JASC system, and SUPERSEDES links visually.
                    </p>
                  </Link>
                </div>
              </section>
            )}
          </div>
        </div>

        {/* Role-tailored action cards */}
        <section
          aria-label="Role workflows"
          className="halite-dash-rise"
          style={{ '--halite-delay': '280ms' }}
        >
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-brand text-lg text-primary">Quick actions for your role</h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {meta.tasks.map((task) => {
              const Icon = task.icon;
              return (
                <Link
                  key={task.to}
                  to={task.to}
                  className="halite-card halite-card-interactive group flex flex-col justify-between p-4"
                >
                  <div>
                    <div className="mb-2.5 inline-flex rounded-lg bg-accent/10 p-2 text-accent">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <h3 className="font-brand text-base text-primary group-hover:text-accent">
                      {task.title}
                    </h3>
                    <p className="mt-1 text-xs leading-relaxed text-secondary">{task.detail}</p>
                  </div>
                  <span className="mt-3 inline-block text-xs font-medium text-accent">
                    {task.cta} →
                  </span>
                </Link>
              );
            })}
          </div>
        </section>
      </div>
    </div>
  );
}

export default function HomePage() {
  const { user } = useAuth();
  useEffect(() => {
    if (!user) clearQueryCache();
  }, [user]);
  if (!user) return <p className="p-6 text-primary">Sign in to open the maintenance workspace.</p>;
  return <HomeContents key={`${user.id}:${user.organization_id}:${user.role}`} user={user} />;
}
