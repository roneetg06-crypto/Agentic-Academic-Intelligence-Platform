export function Card({ children, className = '', padding = 'p-6' }) {
  return (
    <div
      className={`rounded-card border border-border bg-surface shadow-card ${padding} ${className}`}
    >
      {children}
    </div>
  );
}

export function StatCard({ label, value, hint, icon: Icon }) {
  return (
    <Card padding="p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-muted">
            {label}
          </p>
          <p className="mt-2 text-2xl font-bold text-navy-900">{value}</p>
          {hint && <p className="mt-1 text-xs text-muted">{hint}</p>}
        </div>
        {Icon && (
          <div className="rounded-control bg-surface-tint p-2.5 text-primary">
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </Card>
  );
}
