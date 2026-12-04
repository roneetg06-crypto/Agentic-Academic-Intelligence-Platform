import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react';

const ICONS = {
  info: Info,
  success: CheckCircle2,
  error: AlertCircle,
};

const STYLES = {
  info: 'border-primary/30 bg-surface text-ink',
  success: 'border-success/30 bg-surface text-success',
  error: 'border-danger/30 bg-surface text-danger',
};

export function Toast({ message, type = 'info', onClose }) {
  if (!message) return null;
  const Icon = ICONS[type] || Info;
  return (
    <div
      className={`fixed bottom-5 right-5 z-50 flex items-center gap-3 rounded-control border px-4 py-3 text-sm shadow-card ${STYLES[type]}`}
      role="status"
    >
      <Icon className="h-4 w-4 shrink-0" />
      <span>{message}</span>
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          className="ml-2 text-muted hover:text-ink"
          aria-label="Dismiss"
        >
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  );
}
