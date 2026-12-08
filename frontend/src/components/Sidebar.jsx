import { NavLink, Link, useNavigate } from 'react-router-dom';
import { ArrowRightOnRectangleIcon } from '@heroicons/react/24/outline';
import HaliteLogo from './HaliteLogo';
import BrandName from './BrandName';
import { useTheme } from '../context/ThemeContext';
import { useAuth } from '../context/AuthContext';
import { featureNav } from '../app/registry';

// Navigation comes from the feature manifests (see src/app/README.md).
// The manifest names what its badge counts; the shell only knows it is a count.
function NavBadge({ useBadge, badgeLabel, label }) {
  const count = useBadge();
  if (!count || count <= 0) return null;
  return (
    <span
      aria-label={badgeLabel ? badgeLabel(count) : `${count} pending in ${label}`}
      className="absolute right-0 top-0 flex h-5 min-w-5 md:static items-center justify-center rounded-full bg-orange-100 px-1.5 text-xs font-semibold text-[#9A3412] ring-1 ring-orange-300 dark:bg-accent/20 dark:text-accent dark:ring-accent/40"
    >
      {count}
    </span>
  );
}

function NavItem({ item, isDark, exact }) {
  const { to, label, icon: Icon, useBadge, badgeLabel } = item;
  return (
    <NavLink
      to={to}
      end={exact}
      aria-label={label}
      className={({ isActive }) =>
        `group relative flex items-center gap-3 rounded-lg px-3 py-2.5 font-sans text-sm font-medium transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent ${
          isActive
            ? isDark
              ? 'border-l-[3px] border-accent pl-[9px] text-[#F5F5F5]'
              : 'border-l-[3px] border-[#EA580C] bg-gradient-to-r from-orange-500/15 via-amber-400/10 to-white/80 pl-[9px] font-semibold text-[#9A3412] shadow-sm'
            : isDark
              ? 'border-l-[3px] border-transparent text-[#888888] hover:text-primary'
              : 'border-l-[3px] border-transparent text-[#334155] hover:bg-white/75 hover:text-[#0F172A]'
        }`
      }
    >
      <Icon className="h-5 w-5 shrink-0" aria-hidden="true" />
      <span className="sr-only md:not-sr-only md:flex-1">{label}</span>
      {useBadge && <NavBadge useBadge={useBadge} badgeLabel={badgeLabel} label={label} />}
    </NavLink>
  );
}

export default function Sidebar() {
  const { isDark } = useTheme();
  const { isAuthenticated, user, logout } = useAuth();
  const navigate = useNavigate();

  const visibleItems = featureNav.filter(
    item => !item.roles?.length || item.roles.includes(user?.role),
  );

  const handleSignOut = async () => {
    await logout();
    navigate('/login', { replace: true });
  };

  return (
    <aside
      className={`flex h-full w-16 shrink-0 flex-col border-r md:w-64 ${
        isDark
          ? 'border-border-dark bg-black'
          : 'border-[#B8C9DF] bg-gradient-to-b from-[#DCE7F7] via-[#E5EEF9] to-[#EDF1F7]'
      }`}
    >
      <div
        className={`border-b px-3 py-4 md:px-5 md:py-6 ${
          isDark ? 'border-theme' : 'border-[#C2D2E6] bg-white/55'
        }`}
      >
        <Link to="/app/home" className="flex items-center gap-3 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent rounded-md">
          <HaliteLogo className="h-10 w-10" />
          <div className="hidden md:block">
            <BrandName className="text-xl text-accent" />
            <p className="font-sans text-xs text-secondary">Maintenance Intelligence</p>
          </div>
        </Link>
      </div>

      <nav aria-label="Workspace navigation" className="min-h-0 flex-1 space-y-1 overflow-y-auto p-2 md:p-3">
        {visibleItems.map(item => {
          const hasChildNav = visibleItems.some(
            other => other.to !== item.to && other.to.startsWith(`${item.to}/`),
          );
          return <NavItem key={item.to} item={item} isDark={isDark} exact={hasChildNav} />;
        })}
      </nav>

      <div
        className={`border-t p-2 space-y-3 md:p-4 ${
          isDark ? 'border-theme' : 'border-[#C2D2E6] bg-white/50'
        }`}
      >
        {isAuthenticated && user ? (
          <div className="space-y-2.5">
            <div className="hidden items-center justify-between gap-2 md:flex">
              <span className="truncate font-sans text-xs font-medium text-primary">
                {user.full_name}
              </span>
              <span className="rounded border border-orange-300 bg-orange-100 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#9A3412] dark:border-transparent dark:bg-accent/15 dark:text-accent">
                {user.role}
              </span>
            </div>
            <p className="hidden truncate font-mono text-[11px] text-secondary md:block">{user.email}</p>
            <button
              type="button"
              onClick={handleSignOut}
              className="halite-btn-ghost w-full py-1.5 text-xs justify-center"
            >
              <ArrowRightOnRectangleIcon className="h-4 w-4" aria-hidden="true" />
              <span className="sr-only md:not-sr-only">Sign out</span>
            </button>
          </div>
        ) : (
          <p className="sr-only font-sans text-xs text-secondary md:not-sr-only">
            Service history intelligence for maintenance teams
          </p>
        )}
      </div>
    </aside>
  );
}
