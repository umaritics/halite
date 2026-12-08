const TONES = {
  neutral:
    'border-slate-300 bg-slate-100/90 text-slate-700 dark:border-theme dark:bg-transparent dark:text-secondary',
  accent:
    'border-orange-300 bg-orange-100/90 text-[#9A3412] dark:border-accent/50 dark:bg-accent/10 dark:text-accent',
  info:
    'border-sky-300 bg-sky-100/90 text-sky-900 dark:border-sky-500/40 dark:bg-sky-500/10 dark:text-sky-300',
  violet:
    'border-violet-300 bg-violet-100/90 text-violet-900 dark:border-violet-500/40 dark:bg-violet-500/10 dark:text-violet-300',
  success:
    'border-emerald-300 bg-emerald-100/90 text-emerald-900 dark:border-green-600/40 dark:bg-green-600/10 dark:text-green-400',
  warning:
    'border-amber-300 bg-amber-100/90 text-amber-900 dark:border-amber-600/40 dark:bg-amber-500/10 dark:text-amber-400',
  danger:
    'border-rose-300 bg-rose-100/90 text-rose-900 dark:border-red-600/40 dark:bg-red-600/10 dark:text-red-400',
};

export default function Badge({ tone = 'neutral', className = '', children }) {
  return (
    <span
      className={[
        'inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium',
        TONES[tone] || TONES.neutral,
        className,
      ].join(' ')}
    >
      {children}
    </span>
  );
}
