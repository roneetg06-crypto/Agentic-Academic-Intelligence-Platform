import { Loader2 } from 'lucide-react';

const VARIANTS = {
  primary:
    'bg-primary text-white shadow-button hover:bg-primary-hover hover:-translate-y-px active:translate-y-0',
  secondary:
    'bg-surface text-primary border border-primary hover:bg-surface-tint',
  ghost: 'bg-transparent text-ink hover:bg-surface-tint',
  danger: 'bg-danger text-white hover:opacity-95',
  accent: 'bg-accent text-white hover:opacity-95',
};

const SIZES = {
  sm: 'h-9 px-3 text-xs',
  md: 'h-[44px] px-4 text-sm',
  lg: 'h-12 px-6 text-base',
};

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  className = '',
  type = 'button',
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 rounded-control font-medium transition-all duration-150 focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-primary/25 disabled:opacity-50 disabled:pointer-events-none ${VARIANTS[variant]} ${SIZES[size]} ${className}`}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" />}
      {children}
    </button>
  );
}
