import { useState } from 'react';
import { MessageSquare } from 'lucide-react';
import { ChatPanel } from './ChatPanel';

export function ChatLauncher() {
  const [open, setOpen] = useState(false);

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-label="Open RRR Assistant"
        className="fixed bottom-6 right-6 z-40 flex h-12 w-12 items-center justify-center rounded-full bg-primary text-white shadow-button transition-transform hover:scale-105 hover:bg-primary-hover"
      >
        <MessageSquare className="h-5 w-5" />
        <span className="absolute right-0.5 top-0.5 h-2.5 w-2.5 rounded-full bg-accent ring-2 ring-white" />
      </button>

      {open && (
        <div className="fixed inset-0 z-50 flex justify-end bg-navy-900/30">
          <div className="h-full w-full max-w-[440px] border-l border-border bg-surface shadow-card">
            <ChatPanel onClose={() => setOpen(false)} />
          </div>
        </div>
      )}
    </>
  );
}
