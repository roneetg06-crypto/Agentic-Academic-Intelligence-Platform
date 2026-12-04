const baseControl =
  'w-full rounded-control border border-border bg-surface-tint text-ink placeholder:text-muted text-sm transition-colors focus:outline-none focus:border-primary focus-visible:ring-[3px] focus-visible:ring-primary/25 disabled:opacity-50';

export function Input({
  label,
  error,
  icon: Icon,
  className = '',
  id,
  ...props
}) {
  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={id} className="block text-xs font-semibold uppercase tracking-wide text-navy-900">
          {label}
        </label>
      )}
      <div className="relative">
        {Icon && (
          <Icon className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
        )}
        <input
          id={id}
          className={`${baseControl} h-[44px] ${Icon ? 'pl-10 pr-3' : 'px-3'} ${error ? 'border-danger' : ''} ${className}`}
          {...props}
        />
      </div>
      {error && <p className="text-xs text-danger">{error}</p>}
    </div>
  );
}

export function Select({
  label,
  error,
  children,
  className = '',
  id,
  ...props
}) {
  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={id} className="block text-xs font-semibold uppercase tracking-wide text-navy-900">
          {label}
        </label>
      )}
      <select
        id={id}
        className={`${baseControl} h-[44px] px-3 ${error ? 'border-danger' : ''} ${className}`}
        {...props}
      >
        {children}
      </select>
      {error && <p className="text-xs text-danger">{error}</p>}
    </div>
  );
}

export function Textarea({
  label,
  error,
  className = '',
  id,
  rows = 3,
  ...props
}) {
  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={id} className="block text-xs font-semibold uppercase tracking-wide text-navy-900">
          {label}
        </label>
      )}
      <textarea
        id={id}
        rows={rows}
        className={`${baseControl} p-3 ${error ? 'border-danger' : ''} ${className}`}
        {...props}
      />
      {error && <p className="text-xs text-danger">{error}</p>}
    </div>
  );
}
