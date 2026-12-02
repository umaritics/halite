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
      className={`rounded-md p-2 text-secondary transition hover:text-accent ${className}`.trim()}
      aria-label="Toggle theme"
      title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
    >
      {isDark ? <SunIcon className="h-5 w-5" /> : <MoonIcon className="h-5 w-5" />}
    </button>
  );
}
