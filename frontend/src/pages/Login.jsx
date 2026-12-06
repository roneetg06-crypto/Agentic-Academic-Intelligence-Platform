import { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { Eye, EyeOff, Lock, User } from 'lucide-react';
import { AdityaUniversityLogo, CampusConnectLogo } from '../components/brand/Logo';
import { Footer } from '../components/layout/Footer';
import { Button, Input } from '../components/ui';
import { useAuth } from '../context/AuthContext';

const ROLES = [
  { value: 'STUDENT', label: 'Student' },
  { value: 'FACULTY', label: 'Faculty' },
  { value: 'HOD', label: 'HOD' },
];

const ROLE_DASHBOARD = {
  STUDENT: '/student',
  FACULTY: '/faculty',
  HOD: '/hod',
};

function CampusIllustration() {
  return (
    <svg
      viewBox="0 0 380 200"
      className="mt-8 w-full max-w-[360px]"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      {/* Campus building */}
      <rect x="24" y="72" width="136" height="96" rx="6" fill="#FFFFFF" stroke="#0F2F5E" strokeWidth="2" />
      <polygon points="16,72 92,32 168,72" fill="#0F4C97" />
      <rect x="44" y="92" width="20" height="24" rx="2" fill="#E8EFFA" stroke="#0F4C97" strokeWidth="1.5" />
      <rect x="82" y="92" width="20" height="24" rx="2" fill="#E8EFFA" stroke="#0F4C97" strokeWidth="1.5" />
      <rect x="120" y="92" width="20" height="24" rx="2" fill="#E8EFFA" stroke="#0F4C97" strokeWidth="1.5" />
      <rect x="78" y="132" width="28" height="36" rx="2" fill="#0F2F5E" />

      {/* Book stack */}
      <rect x="184" y="144" width="76" height="24" rx="4" fill="#0F4C97" />
      <rect x="190" y="120" width="64" height="24" rx="4" fill="#FFFFFF" stroke="#0F2F5E" strokeWidth="2" />
      <rect x="198" y="98" width="48" height="22" rx="4" fill="#F47B2A" />

      {/* Chart bars */}
      <rect x="278" y="64" width="84" height="104" rx="8" fill="#FFFFFF" stroke="#0F2F5E" strokeWidth="2" />
      <rect x="294" y="122" width="12" height="30" rx="2" fill="#0F4C97" />
      <rect x="314" y="102" width="12" height="50" rx="2" fill="#0F4C97" />
      <rect x="334" y="84" width="12" height="68" rx="2" fill="#F47B2A" />
    </svg>
  );
}

export function Login() {
  const { user, role, login, logout } = useAuth();
  const navigate = useNavigate();

  const [selectedRole, setSelectedRole] = useState('STUDENT');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  if (user && role) {
    return <Navigate to={ROLE_DASHBOARD[role] || '/student'} replace />;
  }

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!email.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setError('Please enter a valid institutional email address.');
      return;
    }
    if (!password) {
      setError('Password is required.');
      return;
    }

    setSubmitting(true);
    try {
      const me = await login(email.trim(), password);
      if (me.role !== selectedRole) {
        const label = ROLES.find((r) => r.value === selectedRole)?.label || selectedRole;
        logout();
        setError(`This account is not a ${label} account.`);
        return;
      }
      navigate(ROLE_DASHBOARD[me.role] || '/student', { replace: true });
    } catch (err) {
      setError(err?.message || 'Invalid credentials');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-canvas">
      <div className="mx-auto w-full max-w-[1200px] px-6 pt-6">
        <AdityaUniversityLogo size={38} />
      </div>

      <main className="page-fade mx-auto grid w-full max-w-[1200px] flex-1 items-center gap-12 px-6 py-10 lg:grid-cols-2">
        {/* Left half (hidden on mobile) */}
        <div className="hidden flex-col items-start lg:flex">
          <CampusConnectLogo size={56} showAssistant />
          <p className="mt-4 max-w-md text-lg font-medium text-navy-900">
            Know the Rules. Track the Records. Lead the Recovery.
          </p>
          <CampusIllustration />
        </div>

        {/* Right half: Login card */}
        <div className="mx-auto w-full max-w-[420px]">
          <div className="rounded-card border border-primary bg-surface p-8 shadow-card">
            <h1 className="text-center text-xl font-bold tracking-wide text-navy-900">
              LOGIN
            </h1>
            <div className="my-4 h-px w-full bg-border" />

            {/* Role selector */}
            <div
              role="radiogroup"
              aria-label="Select role"
              className="mb-5 grid grid-cols-3 gap-2"
            >
              {ROLES.map((r) => {
                const active = selectedRole === r.value;
                return (
                  <button
                    key={r.value}
                    type="button"
                    role="radio"
                    aria-checked={active}
                    onClick={() => setSelectedRole(r.value)}
                    className={`flex items-center justify-center gap-1.5 rounded-full border px-3 py-2 text-xs transition-colors ${
                      active
                        ? 'border-primary bg-surface-tint font-bold text-navy-900'
                        : 'border-border bg-surface text-muted hover:text-ink'
                    }`}
                  >
                    <span
                      className={`h-2 w-2 rounded-full ${
                        active ? 'bg-accent' : 'bg-border'
                      }`}
                    />
                    {r.label}
                  </button>
                );
              })}
            </div>

            <form onSubmit={handleSubmit} className="space-y-4" noValidate>
              <Input
                id="login-email"
                type="email"
                label="Email"
                icon={User}
                placeholder="student1@rrr.edu"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoFocus
                autoComplete="email"
              />

              <div className="space-y-1.5">
                <label
                  htmlFor="login-password"
                  className="block text-xs font-semibold uppercase tracking-wide text-navy-900"
                >
                  Password
                </label>
                <div className="relative">
                  <Lock className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
                  <input
                    id="login-password"
                    type={showPassword ? 'text' : 'password'}
                    placeholder="Enter your password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    autoComplete="current-password"
                    className="h-[44px] w-full rounded-control border border-border bg-surface-tint pl-10 pr-10 text-sm text-ink placeholder:text-muted focus:border-primary focus:outline-none focus-visible:ring-[3px] focus-visible:ring-primary/25"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((v) => !v)}
                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-muted hover:text-ink"
                  >
                    {showPassword ? (
                      <EyeOff className="h-4 w-4" />
                    ) : (
                      <Eye className="h-4 w-4" />
                    )}
                  </button>
                </div>
              </div>

              {error && (
                <p role="alert" className="text-xs font-medium text-danger">
                  {error}
                </p>
              )}

              <Button
                type="submit"
                variant="primary"
                loading={submitting}
                className="w-full"
              >
                LOGIN
              </Button>
            </form>
          </div>

          <div className="mt-3 flex items-center justify-between px-1 text-xs">
            <a href="#terms" className="font-medium text-accent hover:underline">
              Terms and Conditions
            </a>
            <a href="#help" className="font-medium text-accent hover:underline">
              Need help?
            </a>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
