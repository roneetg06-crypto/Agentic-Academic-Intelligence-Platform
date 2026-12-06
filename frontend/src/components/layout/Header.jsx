import { useState } from 'react';
import { Link, NavLink } from 'react-router-dom';
import { ChevronDown, LogOut, Menu, User, X } from 'lucide-react';
import { AdityaUniversityLogo } from '../brand/Logo';
import { Badge } from '../ui/Badge';
import { useAuth } from '../../context/AuthContext';

function getNavItems(role) {
  if (role === 'STUDENT') {
    return [
      { to: '/student', label: 'Dashboard' },
      { to: '/chat', label: 'Assistant' },
    ];
  }
  if (role === 'FACULTY') {
    return [
      { to: '/faculty', label: 'Dashboard' },
      { to: '/chat', label: 'Assistant' },
    ];
  }
  if (role === 'HOD') {
    return [
      { to: '/hod', label: 'Dashboard' },
      { to: '/chat', label: 'Assistant' },
    ];
  }
  return [];
}

export function Header() {
  const { user, role, logout } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const navItems = getNavItems(role);

  const initials = (user?.full_name || 'U')
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  return (
    <header className="sticky top-0 z-40 h-[72px] border-b border-border bg-surface">
      <div className="mx-auto flex h-full max-w-[1200px] items-center justify-between px-6">
        <Link to="/" className="focus-visible:outline-none">
          <AdityaUniversityLogo size={36} />
        </Link>

        <nav className="hidden items-center gap-6 md:flex">
          {navItems.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `border-b-2 py-1 text-sm font-medium transition-colors ${
                  isActive
                    ? 'border-accent text-navy-900'
                    : 'border-transparent text-muted hover:text-ink'
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="hidden items-center gap-3 md:flex">
          {user ? (
            <div className="relative">
              <button
                type="button"
                onClick={() => setMenuOpen((v) => !v)}
                className="flex items-center gap-2.5 rounded-control border border-border bg-surface px-3 py-1.5 text-sm hover:bg-surface-tint"
              >
                <span className="flex h-7 w-7 items-center justify-center rounded-full bg-primary text-xs font-semibold text-white">
                  {initials}
                </span>
                <span className="font-medium text-navy-900">{user.full_name}</span>
                <Badge variant="accent">{role}</Badge>
                <ChevronDown className="h-4 w-4 text-muted" />
              </button>

              {menuOpen && (
                <div className="absolute right-0 mt-2 w-44 rounded-card border border-border bg-surface p-1.5 shadow-card">
                  <Link
                    to="/"
                    onClick={() => setMenuOpen(false)}
                    className="flex items-center gap-2 rounded-control px-3 py-2 text-sm text-ink hover:bg-surface-tint"
                  >
                    <User className="h-4 w-4 text-muted" />
                    Profile
                  </Link>
                  <button
                    type="button"
                    onClick={() => {
                      setMenuOpen(false);
                      logout();
                    }}
                    className="flex w-full items-center gap-2 rounded-control px-3 py-2 text-sm text-danger hover:bg-surface-tint"
                  >
                    <LogOut className="h-4 w-4" />
                    Logout
                  </button>
                </div>
              )}
            </div>
          ) : (
            <Link
              to="/login"
              className="text-sm font-medium text-primary hover:text-primary-hover"
            >
              Sign in
            </Link>
          )}
        </div>

        <button
          type="button"
          onClick={() => setMobileOpen((v) => !v)}
          className="rounded-control p-2 text-navy-900 hover:bg-surface-tint md:hidden"
          aria-label="Toggle menu"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {mobileOpen && (
        <div className="border-b border-border bg-surface px-6 py-4 md:hidden">
          <div className="flex flex-col gap-3">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setMobileOpen(false)}
                className="text-sm font-medium text-navy-900"
              >
                {item.label}
              </NavLink>
            ))}
            {user && (
              <button
                type="button"
                onClick={() => {
                  setMobileOpen(false);
                  logout();
                }}
                className="text-left text-sm font-medium text-danger"
              >
                Logout
              </button>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
