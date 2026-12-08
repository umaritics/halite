import { useCallback, useEffect, useState } from 'react';
import { SunIcon, MoonIcon } from '@heroicons/react/24/outline';
import { useTheme } from '../../context/ThemeContext';
import { useAuth } from '../../context/AuthContext';
import { authAPI, healthAPI, maintenanceAPI } from '../../api/client';
import { formatDetail } from '../../utils/diagnostics';
import HaliteLogo from '../../components/HaliteLogo';
import BrandName from '../../components/BrandName';
import { Button, ErrorCard, PageHeader, Skeleton } from '../../components/ui';

// Mid-I: the software-only tools that used to live here (agent-context export and the
// "Reset knowledge graph" action, which runs a full-graph DETACH DELETE) are no longer
// exposed. A single click on that button would erase the loaded maintenance corpus.
// A row for a /api/health field. Fields the backend did not send are not shown at all,
// so a missing field is never presented as "false" or "no".
function HealthRow({ label, value, warn = false, mono = false }) {
  if (value === undefined || value === null) return null;
  return (
    <div className="flex justify-between items-center">
      <dt className="text-secondary">{label}</dt>
      <dd className={`${mono ? 'font-mono text-xs ' : ''}${warn ? 'text-amber-500 !text-amber-700 dark:!text-amber-400 font-medium' : 'text-accent-ink dark:text-accent font-medium'}`}>{value}</dd>
    </div>
  );
}

const yesNo = (v) => (typeof v === 'boolean' ? (v ? 'Yes' : 'No') : undefined);

export default function Settings() {
  const { theme, toggleTheme, isDark } = useTheme();
  const { isAuthenticated, user } = useAuth();
  // Each request is 'loading' until its first response, then 'ready' or 'error'.
  const [health, setHealth] = useState(null);
  const [healthStatus, setHealthStatus] = useState('loading');
  const [analysis, setAnalysis] = useState(null);
  const [analysisStatus, setAnalysisStatus] = useState('loading');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [pwStatus, setPwStatus] = useState(null);
  const [pwError, setPwError] = useState(null);
  const [pwSubmitting, setPwSubmitting] = useState(false);

  const handlePasswordChange = async (e) => {
    e.preventDefault();
    if (pwSubmitting) return;
    setPwSubmitting(true);
    setPwError(null);
    setPwStatus(null);
    try {
      await authAPI.changePassword(currentPassword, newPassword);
      setCurrentPassword('');
      setNewPassword('');
      setPwStatus('Password updated. Other active sessions were signed out.');
    } catch (err) {
      setPwError(formatDetail(err?.response?.data?.detail) || 'Could not update password.');
    } finally {
      setPwSubmitting(false);
    }
  };

  const loadHealth = useCallback(() => {
    setHealthStatus('loading');
    healthAPI
      .check()
      .then(({ data }) => {
        setHealth(data);
        setHealthStatus(data ? 'ready' : 'error');
      })
      .catch(() => {
        setHealth(null);
        setHealthStatus('error');
      });
  }, []);

  const loadAnalysis = useCallback(() => {
    setAnalysisStatus('loading');
    maintenanceAPI
      .analysisStatus()
      .then(({ data }) => {
        setAnalysis(data);
        setAnalysisStatus(data ? 'ready' : 'error');
      })
      .catch(() => {
        setAnalysis(null);
        setAnalysisStatus('error');
      });
  }, []);

  useEffect(() => {
    loadHealth();
    loadAnalysis();
  }, [loadHealth, loadAnalysis]);

  return (
    <div className="h-full overflow-y-auto">
      <div className="px-6 pt-4">
        <PageHeader title="Settings" description="Appearance and system status" />
      </div>

      <div className="mx-auto max-w-2xl space-y-6 p-6">

        <section className="halite-card halite-tint-orange p-6">
          <div className="flex items-center gap-6">
            <HaliteLogo className="h-16 w-16" />
            <div>
              <h2 className="font-brand text-lg text-primary">
                <BrandName className="text-accent" /> Theme
              </h2>
              <p className="mt-1 font-sans text-sm text-secondary">
                Rich layered aviation-blueprint light mode or classic OLED dark mode.
              </p>
            </div>
          </div>

          <div className="mt-6 flex items-center justify-between rounded-lg border border-theme bg-page/60 p-4 dark:bg-surface">
            <div className="flex items-center gap-3">
              {isDark ? (
                <MoonIcon className="h-5 w-5 text-accent" aria-hidden="true" />
              ) : (
                <SunIcon className="h-5 w-5 text-accent-ink dark:text-accent" aria-hidden="true" />
              )}
              <div>
                <p className="font-sans text-sm font-medium text-primary">
                  {isDark ? 'Dark Mode' : 'Light Mode'}
                </p>
                <p className="font-sans text-xs text-secondary">Currently using {theme} theme</p>
              </div>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={isDark}
              aria-label="Dark mode"
              onClick={toggleTheme}
              className={`relative h-7 w-12 rounded-full transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 ${
                isDark ? 'bg-accent' : 'bg-slate-400'
              }`}
            >
              <span
                className={`absolute top-0.5 h-6 w-6 rounded-full bg-white shadow transition ${
                  isDark ? 'left-5' : 'left-0.5'
                }`}
              />
            </button>
          </div>
        </section>

        <section className="halite-card halite-tint-sky p-6">
          <h2 className="font-brand text-lg text-primary">Conflict-analysis coverage</h2>
          {analysisStatus === 'loading' ? (
            <Skeleton className="mt-4" lines={2} />
          ) : analysisStatus === 'ready' ? (
            <dl className="mt-4 grid grid-cols-2 gap-3 text-sm sm:grid-cols-5">
              {['total', 'unscored', 'scored', 'needs_review', 'reviewed'].map((key) => (
                <div key={key}><dt className="text-secondary">{key.replaceAll('_', ' ')}</dt><dd className="text-xl text-primary">{analysis[key] ?? 0}</dd></div>
              ))}
            </dl>
          ) : (
            <div className="mt-4">
              <ErrorCard
                message="Analysis coverage unavailable."
                onRetry={loadAnalysis}
              />
            </div>
          )}
        </section>

        <section className="halite-card halite-tint-emerald p-6">
          <h2 className="font-brand text-lg text-primary">System Status</h2>
          {healthStatus === 'loading' ? (
            <Skeleton className="mt-4" lines={5} />
          ) : healthStatus === 'ready' ? (
            <dl className="mt-4 space-y-3 font-sans text-sm">
              <div className="flex justify-between items-center">
                <dt className="text-secondary">Graph Mode</dt>
                <dd>
                  {health.graph_mode === 'memory' ? (
                    <span className="inline-flex items-center rounded-full bg-amber-500/15 px-2.5 py-0.5 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-500/30 dark:text-amber-400">Memory (Demo)</span>
                  ) : (
                    <span className="font-medium text-accent-ink dark:text-accent">{health.graph_mode}</span>
                  )}
                </dd>
              </div>
              <div className="flex justify-between items-center">
                <dt className="text-secondary">LLM Mode</dt>
                <dd>
                  {health.llm_mode === 'fallback' ? (
                    <span className="inline-flex items-center rounded-full bg-amber-500/15 px-2.5 py-0.5 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-500/30 dark:text-amber-400">Fallback (Stubbed)</span>
                  ) : (
                    <span className="font-medium text-accent-ink dark:text-accent">{health.llm_mode}</span>
                  )}
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-secondary">Pinned Model</dt>
                <dd className="font-medium text-accent-ink dark:text-accent">{health.model || 'unknown'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-secondary">Maintenance Records</dt>
                <dd className="font-medium text-accent-ink dark:text-accent">{health.maintenance_record_count || 0} ingested</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-secondary">Confidence Threshold</dt>
                <dd className="font-medium text-accent-ink dark:text-accent">{health.maint_threshold?.toFixed(2) || '0.50'}</dd>
              </div>
              <HealthRow label="Corpus Loaded" value={yesNo(health.maintenance_corpus_loaded)} warn={health.maintenance_corpus_loaded === false} />
              <HealthRow label="In-Memory Graph" value={yesNo(health.using_memory_graph)} warn={health.using_memory_graph === true} />
              <HealthRow label="Neo4j Configured" value={yesNo(health.neo4j_configured)} warn={health.neo4j_configured === false} />
              <HealthRow label="Groq Configured" value={yesNo(health.groq_configured)} warn={health.groq_configured === false} />
              <HealthRow label="Demo Mode" value={yesNo(health.demo_mode)} warn={health.demo_mode === true} />
              <HealthRow
                label="Model Fallbacks Used"
                value={typeof health.fallback_invocations === 'number' ? health.fallback_invocations : undefined}
                warn={health.fallback_invocations > 0}
              />
              <HealthRow label="Identity Store" value={health.auth_db_mode} warn={health.auth_db_mode === 'unconfigured'} />
              <HealthRow
                label="Deployed Version"
                value={health.git_sha && health.git_sha !== 'unknown' ? String(health.git_sha).slice(0, 8) : undefined}
                mono
              />
            </dl>
          ) : (
            <div className="mt-4">
              <ErrorCard
                message="Backend not reachable. Start the API server."
                onRetry={loadHealth}
              />
            </div>
          )}
        </section>

        {isAuthenticated && user && (
          <section className="halite-card halite-tint-violet p-6">
            <h2 className="font-brand text-lg text-primary">Account security</h2>
            <p className="mt-1 font-sans text-xs text-secondary">
              Signed in as <span className="font-mono text-primary">{user.email}</span> ({user.role}).
            </p>
            {pwStatus && (
              <p role="status" className="mt-3 rounded bg-accent/15 px-3 py-2 font-sans text-xs font-medium text-accent-ink dark:text-accent">
                {pwStatus}
              </p>
            )}
            {pwError && (
              <p role="alert" className="mt-3 rounded bg-red-500/15 px-3 py-2 font-sans text-xs font-medium text-red-700 dark:text-red-400">
                {pwError}
              </p>
            )}
            <form onSubmit={handlePasswordChange} className="mt-4 space-y-4">
              <div>
                <label htmlFor="pw-current" className="halite-label">Current password</label>
                <input
                  id="pw-current"
                  type="password"
                  autoComplete="current-password"
                  required
                  placeholder="Enter current password"
                  aria-label="Current password"
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  className="halite-input"
                />
              </div>
              <div>
                <label htmlFor="pw-new" className="halite-label">New password</label>
                <input
                  id="pw-new"
                  type="password"
                  autoComplete="new-password"
                  minLength={10}
                  required
                  placeholder="Min 10 chars, letters + numbers"
                  aria-label="New password"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="halite-input"
                />
              </div>
              <Button type="submit" loading={pwSubmitting}>
                {pwSubmitting ? 'Updating…' : 'Update password'}
              </Button>
            </form>
          </section>
        )}

        <section className="halite-card p-6">
          <h2 className="font-brand text-lg text-primary">
            About <BrandName className="text-accent" />
          </h2>
          <p className="mt-2 font-sans text-sm text-secondary">
            <BrandName className="text-accent" /> turns historical maintenance service records into an
            evidence-aware knowledge graph: it ranks what to investigate next, links each suggestion to
            its source records, and flags records that later reports corrected. It is decision support
            only. Approved maintenance documentation and qualified personnel remain authoritative.
            Built for FAST NUCES FYP.
          </p>
        </section>
      </div>
    </div>
  );
}
