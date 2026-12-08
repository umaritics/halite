import { Link } from 'react-router-dom';
import { MoonIcon, SunIcon } from '@heroicons/react/24/outline';
import { useTheme } from '../../context/ThemeContext';
import { useAuth } from '../../context/AuthContext';
import BrandName from '../../components/BrandName';
import HaliteLogo from '../../components/HaliteLogo';

const navLinks = [
  { label: 'About', href: '#about' },
  { label: 'Features', href: '#features' },
  { label: 'Investigations', to: '/app/investigations' },
  { label: 'Graph', to: '/app/graph' },
  { label: 'Workflow', href: '#how-it-works' },
];

export default function Navbar() {
  const { isDark, toggleTheme } = useTheme();
  const { isAuthenticated } = useAuth();

  return (
    <nav
      aria-label="Primary"
      className={`fixed top-0 z-50 flex h-14 w-full items-center border-b px-6 backdrop-blur-[12px] ${
        isDark
          ? 'border-border-dark bg-black/85'
          : 'border-[#B8C9DF] bg-white/85 shadow-sm'
      }`}
    >
      <Link to="/" className="flex items-center gap-3 rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent">
        <HaliteLogo className="h-9 w-9" />
        <BrandName className="text-2xl text-accent" />
      </Link>

      <div className="absolute left-1/2 hidden -translate-x-1/2 items-center gap-8 md:flex">
        {navLinks.map((link) =>
          link.to ? (
            <Link
              key={link.label}
              to={link.to}
              className="font-sans text-sm font-medium text-secondary transition hover:text-primary"
            >
              {link.label}
            </Link>
          ) : (
            <a
              key={link.label}
              href={link.href}
              className="font-sans text-sm font-medium text-secondary transition hover:text-primary"
            >
              {link.label}
            </a>
          )
        )}
      </div>

      <div className="ml-auto flex items-center gap-3">
        <button
          type="button"
          onClick={toggleTheme}
          className={`rounded-lg p-2 transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
            isDark
              ? 'text-[#888888] hover:text-accent'
              : 'border border-[#B8C9DF] bg-white text-[#1E293B] hover:border-[#0284C7] hover:bg-sky-50 hover:text-[#0369A1]'
          }`}
          aria-label="Toggle theme"
          title={isDark ? 'Switch to light mode' : 'Switch to dark mode'}
        >
          {isDark ? <SunIcon className="h-5 w-5" aria-hidden="true" /> : <MoonIcon className="h-5 w-5" aria-hidden="true" />}
        </button>
        <Link
          to={isAuthenticated ? '/app/home' : '/login'}
          className="halite-btn-outline text-sm"
        >
          {isAuthenticated ? 'Open Workspace' : 'Sign in'}
        </Link>
      </div>
    </nav>
  );
}
