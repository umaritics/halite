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
  ShieldCheckIcon,
  UsersIcon,
  WrenchScrewdriverIcon,
} from '@heroicons/react/24/outline';
import api, { healthAPI } from '../../api/client';
import { Badge, Skeleton } from '../../components/ui';
import { useAuth } from '../../context/AuthContext';
import { evaluationAPI } from '../evaluation/api';
import { sessionsAPI } from '../investigation/api';
import { PageHeader } from '../investigation/feedback';

const SUMMARY_PATHS = ['/retrieval/summary', '/integrity/summary', '/sessions/summary'];

const ROLE_META = {
  technician: {
    label: 'Technician workspace',
    badge: 'Technician',
    description:
      'Run evidence-grounded investigations, search historical fleet faults, and inspect aircraft timelines.',
    primaryAction: { label: 'New investigation', to: '/app/investigations' },
    secondaryAction: { label: 'Evidence Search', to: '/app/search' },
    widgetOrder: ['Investigation sessions', 'Retrieval and ranking', 'Record integrity'],
    tasks: [
      {
        title: 'Investigate an active fault',
        detail: 'Start or resume a multi-turn Copilot session backed by aircraft and fleet records.',
        to: '/app/investigations',
        cta: 'Open investigations',
        icon: MagnifyingGlassIcon,
      },
      {
        title: 'Search historical evidence',
        detail: 'Compare BM25, dense semantic, and hybrid RRF matches across scopes.',
        to: '/app/search',
        cta: 'Search evidence',
        icon: MagnifyingGlassCircleIcon,
      },
      {
        title: 'Inspect fleet & aircraft timelines',
        detail: 'View aircraft records, JASC codes, and superseded report chains.',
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
      'Adjudicate conflicting reports, monitor record-integrity calibration, and oversee team investigations.',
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
        detail: 'Inspect open technician sessions across your organisation and register aircraft.',
        to: '/app/investigations',
        cta: 'Team investigations',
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

function HomeContents({ user }) {
  const role = ROLE_META[user?.role] ? user.role : 'technician';
  const meta = ROLE_META[role];
  const isSupervisorOrAdmin = role === 'supervisor' || role === 'admin';

  const [widgets, setWidgets] = useState([]);
  const [recent, setRecent] = useState([]);
  const [teamOpen, setTeamOpen] = useState([]);
  const [evalSummary, setEvalSummary] = useState(null);
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [allFailed, setAllFailed] = useState(false);
  const [recentFailed, setRecentFailed] = useState(false);
  const [recentLoading, setRecentLoading] = useState(true);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    const abort = new AbortController();
    setLoading(true);
    setAllFailed(false);
    setRecentFailed(false);
    setRecentLoading(true);
    setWidgets([]);
    setRecent([]);
    setTeamOpen([]);
    setEvalSummary(null);
    setHealth(null);

    Promise.allSettled(
      SUMMARY_PATHS.map((path) => api.get(path, { signal: abort.signal, timeout: 15000 })),
    )
      .then((results) => {
        if (abort.signal.aborted) return;
        const good = results
          .filter((result) => result.status === 'fulfilled')
          .map((result) => result.value.data);
        setWidgets(good);
        setAllFailed(good.length === 0);
      })
      .finally(() => {
        if (!abort.signal.aborted) setLoading(false);
      });

    sessionsAPI
      .list({ mine: true, limit: 5 }, abort.signal)
      .then(({ data }) => {
        if (!abort.signal.aborted) setRecent(data.items || []);
      })
      .catch(() => {
        if (!abort.signal.aborted) setRecentFailed(true);
      })
      .finally(() => {
        if (!abort.signal.aborted) setRecentLoading(false);
      });

    if (isSupervisorOrAdmin && typeof sessionsAPI.list === 'function') {
      sessionsAPI
        .list({ status: 'open', mine: false, limit: 5 }, abort.signal)
        .then(({ data }) => {
          if (!abort.signal.aborted && data?.items) setTeamOpen(data.items);
        })
        .catch(() => {});
    }

    if (isSupervisorOrAdmin && typeof evaluationAPI?.summary === 'function') {
      evaluationAPI
        .summary(abort.signal)
        .then(({ data }) => {
          if (!abort.signal.aborted && data) setEvalSummary(data);
        })
        .catch(() => {});
    }

    if (role === 'admin' && typeof healthAPI?.check === 'function') {
      healthAPI
        .check()
        .then(({ data }) => {
          if (!abort.signal.aborted && data) setHealth(data);
        })
        .catch(() => {});
    }

    return () => abort.abort();
  }, [isSupervisorOrAdmin, reload, role]);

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
      <div className="mx-auto max-w-7xl space-y-6">
        <PageHeader
          title={meta.label}
          description={meta.description}
        >
          <Badge tone="accent">{meta.badge}</Badge>
          <Link className="halite-btn-outline" to={meta.secondaryAction.to}>
            {meta.secondaryAction.label}
          </Link>
          <Link className="halite-btn-primary" to={meta.primaryAction.to}>
            {meta.primaryAction.label}
          </Link>
        </PageHeader>

        {/* Role greeting + dynamic highlight strip (strictly API-backed, never invented) */}
        <section
          aria-label="Role overview"
          className="halite-card flex flex-wrap items-center justify-between gap-4 p-5"
        >
          <div className="min-w-0 space-y-1">
            <p className="eyebrow">Signed in · {meta.badge}</p>
            <h2 className="font-brand text-xl text-primary">
              {user?.full_name ? `Welcome, ${user.full_name}` : 'Maintenance intelligence overview'}
            </h2>
            <p className="text-sm text-secondary">
              {role === 'supervisor' && awaitingStat
                ? `${awaitingStat.value} record${awaitingStat.value === 1 ? '' : 's'} currently awaiting human review.`
                : role === 'admin' && health
                  ? `Graph: ${health.graph_mode || 'unknown'} · LLM: ${health.llm_mode || 'unknown'} · ${health.maintenance_record_count ?? '—'} maintenance records`
                  : 'Every suggestion links to stored FAA service records and verified human review status.'}
            </p>
          </div>
          {evalSummary?.stats?.length > 0 && isSupervisorOrAdmin && (
            <div className="flex flex-wrap gap-3">
              {evalSummary.stats.slice(0, 2).map((stat) => (
                <div key={stat.label} className="rounded-xl border border-theme px-4 py-2.5">
                  <p className="text-[11px] uppercase tracking-wider text-secondary">{stat.label}</p>
                  <p className="font-brand text-lg text-accent">{stat.value}</p>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Role-tailored action cards */}
        <section aria-label="Role workflows">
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
                  className="halite-card group flex flex-col justify-between p-5 transition hover:border-accent"
                >
                  <div>
                    <div className="mb-3 inline-flex rounded-lg bg-accent/10 p-2 text-accent">
                      <Icon className="h-5 w-5" />
                    </div>
                    <h3 className="font-brand text-base text-primary group-hover:text-accent">
                      {task.title}
                    </h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-secondary">{task.detail}</p>
                  </div>
                  <span className="mt-4 inline-block text-xs font-medium text-accent">
                    {task.cta} →
                  </span>
                </Link>
              );
            })}
          </div>
        </section>

        {/* Module summary insights */}
        {loading && (
          <div role="status" className="space-y-2">
            <p className="text-sm text-secondary">Loading workspace summaries…</p>
            <Skeleton variant="card" lines={3} />
          </div>
        )}

        {allFailed && (
          <div role="alert" className="halite-card p-4 text-sm text-primary">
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
          <div className="grid items-start gap-4 lg:grid-cols-3">
            {orderedWidgets.map((widget) => (
              <section key={widget.title} className="halite-card min-w-0 p-5">
                <h2 className="font-brand text-lg text-primary">{widget.title}</h2>
                {(widget.stats || []).length === 0 ? (
                  <p className="mt-3 text-sm text-secondary">No summary data is available yet.</p>
                ) : (
                  <>
                    <dl className="mt-4 space-y-3">
                      {widget.stats.map((stat) => (
                        <div key={stat.label}>
                          <dt className="text-sm text-secondary">{stat.label}</dt>
                          <dd className="font-brand text-2xl text-primary">{stat.value}</dd>
                          {stat.hint && <p className="text-xs text-secondary">{stat.hint}</p>}
                        </div>
                      ))}
                    </dl>
                    {widget.link && (
                      <Link
                        className="mt-4 inline-block text-sm text-accent underline"
                        to={widget.link}
                      >
                        Open {widget.title.toLowerCase()}
                      </Link>
                    )}
                  </>
                )}
              </section>
            ))}
          </div>
        )}

        {/* Role-specific live activity sections */}
        <div className={`grid gap-4 ${isSupervisorOrAdmin ? 'lg:grid-cols-2' : ''}`}>
          <section className="halite-card p-5" aria-label="Recent investigations">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-brand text-lg text-primary">Recent investigations</h2>
              <Link className="text-xs font-medium text-accent hover:underline" to="/app/investigations">
                View all →
              </Link>
            </div>
            {recentLoading ? (
              <p role="status" className="mt-3 text-sm text-secondary">
                Loading recent investigations…
              </p>
            ) : recentFailed ? (
              <p className="mt-3 text-sm text-secondary">Recent investigations could not be loaded.</p>
            ) : recent.length === 0 ? (
              <p className="mt-3 text-sm text-secondary">
                No investigations yet. Start one to save your work.
              </p>
            ) : (
              <ul className="mt-3 space-y-3">
                {recent.map((item) => (
                  <li
                    key={item.id}
                    className="flex flex-wrap justify-between gap-2 border-t border-theme pt-3"
                  >
                    <Link
                      className="break-all text-sm text-accent underline"
                      to={`/app/investigations/${encodeURIComponent(item.id)}`}
                    >
                      {item.title}
                    </Link>
                    <span className="text-xs text-secondary">
                      {item.asset_tail || 'All fleet'} · {item.status} · {item.turn_count} turns
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {isSupervisorOrAdmin && (
            <section className="halite-card p-5" aria-label="Active team & system status">
              {role === 'admin' && health ? (
                <>
                  <div className="flex items-center justify-between gap-2">
                    <h2 className="font-brand text-lg text-primary">Runtime health</h2>
                    <Link className="text-xs font-medium text-accent hover:underline" to="/app/settings">
                      Full diagnostics →
                    </Link>
                  </div>
                  <dl className="mt-4 grid gap-3 text-xs sm:grid-cols-2">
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
                      <dd className="mt-1 truncate font-mono text-sm text-primary">{health.model || 'unknown'}</dd>
                    </div>
                    <div className="rounded-lg border border-theme p-3">
                      <dt className="text-secondary">Identity store</dt>
                      <dd className="mt-1 font-mono text-sm text-primary">{health.auth_db_mode || 'unknown'}</dd>
                    </div>
                  </dl>
                </>
              ) : (
                <>
                  <div className="flex items-center justify-between gap-2">
                    <h2 className="font-brand text-lg text-primary">Open team investigations</h2>
                    <Link className="text-xs font-medium text-accent hover:underline" to="/app/investigations">
                      Inspect queue →
                    </Link>
                  </div>
                  {teamOpen.length === 0 ? (
                    <p className="mt-3 text-sm text-secondary">
                      No open team investigations found.
                    </p>
                  ) : (
                    <ul className="mt-3 space-y-3">
                      {teamOpen.map((item) => (
                        <li
                          key={item.id}
                          className="flex flex-wrap justify-between gap-2 border-t border-theme pt-3"
                        >
                          <Link
                            className="break-all text-sm text-accent underline"
                            to={`/app/investigations/${encodeURIComponent(item.id)}`}
                          >
                            {item.title}
                          </Link>
                          <span className="text-xs text-secondary">
                            {item.asset_tail || 'All fleet'} · {item.turn_count} turns
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                </>
              )}
            </section>
          )}
        </div>
      </div>
    </div>
  );
}

export default function HomePage() {
  const { user } = useAuth();
  if (!user) return <p className="p-6 text-primary">Sign in to open the maintenance workspace.</p>;
  return <HomeContents key={`${user.id}:${user.organization_id}:${user.role}`} user={user} />;
}
