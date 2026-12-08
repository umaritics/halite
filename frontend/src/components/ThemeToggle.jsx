import { MoonIcon, SunIcon } from '@heroicons/react/24/outline';
import { useTheme } from '../context/ThemeContext';

export default function ThemeToggle({ className = '' }) {
  const theme = useTheme();
  if (!theme?.toggleTheme) return null;

  const { isDark, toggleTheme } = theme;
  return (
    <button
      type="button"
      onClick={toggleTheme}
      className={`rounded-lg p-2 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
        isDark
          ? 'text-secondary hover:text-accent'
          : 'border border-[#B8C9DF] bg-white/90 text-[#1E293B] shadow-sm hover:border-[#0284C7] hover:bg-sky-50 hover:text-[#0369A1]'
      } ${className}`.trim()}
      aria-label="Toggle theme"
      title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
    >
      {isDark ? (
        <SunIcon className="h-5 w-5" aria-hidden="true" />
      ) : (
        <MoonIcon className="h-5 w-5" aria-hidden="true" />
      )}
    </button>
  );
}
