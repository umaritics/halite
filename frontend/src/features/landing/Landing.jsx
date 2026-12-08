import { Link } from 'react-router-dom';
import BackgroundGraph from './BackgroundGraph';
import CrystalMount from './CrystalMount';
import Footer from './Footer';
import BrandName from '../../components/BrandName';
import Navbar from './Navbar';
import { useTheme } from '../../context/ThemeContext';

const features = [
  {
    title: 'Asset Knowledge Graph',
    tint: 'halite-tint-orange',
    iconBg: 'bg-orange-100 text-[#EA580C] dark:bg-transparent dark:text-accent',
    stroke: '#EA580C',
    body: 'Assets, service records and components are nodes. Every record keeps its date and its original report ID.',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" className="h-7 w-7" aria-hidden="true">
        <circle cx="6" cy="6" r="2.5" stroke="currentColor" strokeWidth="1.6" />
        <circle cx="18" cy="6" r="2.5" stroke="currentColor" strokeWidth="1.6" />
        <circle cx="12" cy="18" r="2.5" stroke="currentColor" strokeWidth="1.6" />
        <line x1="8" y1="7" x2="16" y2="7" stroke="currentColor" strokeWidth="1.2" opacity="0.65" />
        <line x1="7" y1="8" x2="11" y2="16" stroke="currentColor" strokeWidth="1.2" opacity="0.65" />
        <line x1="17" y1="8" x2="13" y2="16" stroke="currentColor" strokeWidth="1.2" opacity="0.65" />
      </svg>
    ),
  },
  {
    title: 'Evidence-Linked Diagnostics',
    tint: 'halite-tint-sky',
    iconBg: 'bg-sky-100 text-[#0284C7] dark:bg-transparent dark:text-accent',
    stroke: '#0284C7',
    body: 'Describe a symptom and get ranked investigation checks, each tied to the historical records that support it.',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" className="h-7 w-7" aria-hidden="true">
        <path
          d="M4 5h16v10H8l-4 4V5z"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinejoin="round"
        />
        <line x1="8" y1="9" x2="16" y2="9" stroke="currentColor" strokeWidth="1.2" opacity="0.65" />
        <line x1="8" y1="12" x2="13" y2="12" stroke="currentColor" strokeWidth="1.2" opacity="0.65" />
      </svg>
    ),
  },
  {
    title: 'Correction-Aware Review',
    tint: 'halite-tint-emerald',
    iconBg: 'bg-emerald-100 text-[#059669] dark:bg-transparent dark:text-accent',
    stroke: '#059669',
    body: 'When a later report corrects an earlier one, Halite flags it and scores its confidence. Uncertain cases go to a human reviewer.',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" className="h-7 w-7" aria-hidden="true">
        <path
          d="M12 3l9 16H3L12 3z"
          stroke="currentColor"
          strokeWidth="1.6"
          strokeLinejoin="round"
        />
        <line x1="12" y1="9" x2="12" y2="13" stroke="currentColor" strokeWidth="1.6" />
        <circle cx="12" cy="16.5" r="0.85" fill="currentColor" />
      </svg>
    ),
  },
];

const steps = [
  {
    num: '1',
    label: 'Ingest',
    badgeClass: 'bg-orange-100 text-[#9A3412] border-orange-300 dark:bg-transparent dark:border-theme dark:text-accent',
    desc: 'Load FAA Service Difficulty Reports into the graph.',
  },
  {
    num: '2',
    label: 'Map',
    badgeClass: 'bg-sky-100 text-sky-900 border-sky-300 dark:bg-transparent dark:border-theme dark:text-accent',
    desc: 'Records link to their asset and component in dated order.',
  },
  {
    num: '3',
    label: 'Diagnose',
    badgeClass: 'bg-violet-100 text-violet-900 border-violet-300 dark:bg-transparent dark:border-theme dark:text-accent',
    desc: 'Describe a symptom. Get ranked checks with cited source records.',
  },
  {
    num: '4',
    label: 'Review',
    badgeClass: 'bg-emerald-100 text-emerald-900 border-emerald-300 dark:bg-transparent dark:border-theme dark:text-accent',
    desc: 'Uncertain corrections are routed to a human review queue.',
  },
];

export default function Landing() {
  const { isDark } = useTheme();

  return (
    <div className="relative min-h-screen bg-page">
      <BackgroundGraph />
      <Navbar />

      <main>
        {/* Hero */}
        <section className="relative z-10 flex min-h-screen items-center px-6 pb-10 pt-24 lg:pb-0 lg:pt-14">
          <div className="mx-auto grid w-full max-w-6xl items-center gap-12 lg:grid-cols-2">
            <div id="about" className="min-w-0">
              <p className="eyebrow">MAINTENANCE DIAGNOSTICS AND ASSET INTELLIGENCE</p>
              <h1 className="font-brand mt-4 text-[40px] leading-[1.1] text-primary sm:text-[56px]">
                Years of service records. One traceable place to start.
              </h1>
              <p className="mt-6 font-sans text-base text-secondary">
                Halite links aircraft service reports into a knowledge graph, flags records
                that later reports corrected, and ranks what to investigate next, with every
                suggestion tied back to its source record.
              </p>
              <div className="mt-8 flex flex-wrap gap-4">
                <Link
                  to="/app/home"
                  className="halite-btn-primary px-7 py-3 text-sm font-semibold"
                >
                  Open the Workspace
                </Link>
                <Link
                  to="/app/investigations"
                  className="halite-btn-ghost px-7 py-3 text-sm"
                >
                  Run an Investigation
                </Link>
              </div>
              <p className="mt-6 font-sans text-xs text-secondary">
                ✦ Built on FAA Service Difficulty Reports · ✦ Cited record IDs verified against the graph · ✦ Decision support, not a repair authority
              </p>
            </div>
            <div className="flex min-w-0 justify-center">
              <CrystalMount />
            </div>
          </div>
        </section>

        {/* Features */}
        <section id="features" className="relative z-10 px-6 py-[100px]">
          <div className="mx-auto max-w-6xl">
            <p className="eyebrow">WHAT HALITE DOES</p>
            <h2 className="font-brand mt-3 text-[40px] text-primary">
              Every suggestion. Every source. Always traceable.
            </h2>
            <div className="mt-12 grid gap-6 md:grid-cols-3">
              {features.map((f) => (
                <div key={f.title} className={`feature-card ${f.tint}`}>
                  <div className={`mb-4 inline-flex rounded-xl p-2.5 dark:p-0 ${f.iconBg}`}>
                    {f.icon}
                  </div>
                  <h3 className="font-brand text-lg text-primary">{f.title}</h3>
                  <p className="mt-2 font-sans text-sm text-secondary">{f.body}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* How it works */}
        <section
          id="how-it-works"
          className={`relative z-10 border-y px-6 py-20 ${
            isDark
              ? 'border-border-dark bg-section-dark'
              : 'border-[#B8C9DF] bg-gradient-to-br from-[#DCE8F8] via-[#E8EFF8] to-[#F5EFEA]'
          }`}
        >
          <div className="mx-auto max-w-6xl">
            <p className="eyebrow">WORKFLOW ARCHITECTURE</p>
            <h2 className="font-brand mt-2 text-[36px] text-primary">
              From service report to traceable evidence.
            </h2>
            <div className="mt-12 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
              {steps.map((step) => (
                <div key={step.num} className="halite-card relative p-5 pt-12">
                  <span
                    className={`font-brand absolute left-4 top-4 inline-flex h-8 w-8 items-center justify-center rounded-lg border text-sm ${step.badgeClass}`}
                    aria-hidden="true"
                  >
                    {step.num}
                  </span>
                  <h3 className="font-sans text-lg font-semibold text-primary">{step.label}</h3>
                  <p className="mt-2 font-sans text-sm text-secondary">{step.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* CTA */}
        <section className="relative z-10 px-6 py-[120px] text-center">
          <h2 className="font-brand text-[48px] text-primary">
            See <BrandName className="text-accent" /> in action.
          </h2>
          <p className="mx-auto mt-4 max-w-lg font-sans text-base text-secondary">
            Open an asset, describe a symptom, and follow each citation back to its source record.
            Approved maintenance documentation and qualified personnel remain authoritative.
          </p>
          <Link
            to="/app/home"
            className="halite-btn-primary mt-8 inline-flex px-10 py-4 text-lg font-semibold"
          >
            Open the Workspace →
          </Link>
        </section>
      </main>

      <Footer />
    </div>
  );
}
