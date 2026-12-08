import { count } from './format';

const TINTS = ['halite-tint-orange', 'halite-tint-sky', 'halite-tint-violet', 'halite-tint-emerald'];

export default function StatCounters({ stats }) {
  return (
    <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" aria-label="Record integrity counts">
      {stats.map((stat, idx) => (
        <li key={stat.label} className={`halite-card ${TINTS[idx % TINTS.length]} p-4`}>
          <p className="text-sm text-secondary">{stat.label}</p>
          <p className="mt-1 font-brand text-3xl text-primary">{count(stat.value)}</p>
          {stat.hint && <p className="mt-2 text-xs text-secondary">{stat.hint}</p>}
        </li>
      ))}
    </ul>
  );
}
