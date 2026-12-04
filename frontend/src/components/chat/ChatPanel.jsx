import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowUp, BookOpen, RefreshCw, X } from 'lucide-react';
import { Logo } from '../brand/Logo';
import { Button } from '../ui';
import { useAuth } from '../../context/AuthContext';
import api from '../../lib/api';

const SUGGESTED_BY_ROLE = {
  STUDENT: [
    'What is my attendance in DBMS?',
    'What is the minimum attendance for exams?',
  ],
  FACULTY: [
    'Who in CS301 is below 75%?',
    'Draft a plan for 22CSE005',
  ],
  HOD: [
    'What is the condonation policy for attendance?',
    'What is the minimum internal marks requirement?',
  ],
};

const AGENT_LABELS = {
  policy: 'Policy',
  academic: 'Academic',
  early_warning: 'Support Plan',
};

function renderMarkdownLite(text) {
  return text.split('\n').map((line, idx) => {
    const parts = line.split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
      part.startsWith('**') && part.endsWith('**') ? (
        <strong key={i} className="font-semibold">
          {part.slice(2, -2)}
        </strong>
      ) : (
        part
      )
    );
    if (line.trim().startsWith('- ')) {
      return (
        <li key={idx} className="ml-4 list-disc">
          {parts}
        </li>
      );
    }
    return (
      <p key={idx} className={idx > 0 ? 'mt-1' : ''}>
        {parts}
      </p>
    );
  });
}

export function ChatPanel({ onClose, fullHeight = false }) {
  const { role } = useAuth();
  const navigate = useNavigate();
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [offline, setOffline] = useState(!navigator.onLine);
  const endRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    inputRef.current?.focus();
    const onOnline = () => setOffline(false);
    const onOffline = () => setOffline(true);
    window.addEventListener('online', onOnline);
    window.addEventListener('offline', onOffline);
    return () => {
      window.removeEventListener('online', onOnline);
      window.removeEventListener('offline', onOffline);
    };
  }, []);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loading]);

  const sendMessage = async (textToSend) => {
    const trimmed = (textToSend ?? input).trim();
    if (!trimmed || loading) return;

    const userMsg = {
      id: Date.now(),
      sender: 'user',
      text: trimmed,
      time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };
    setMessages((prev) => [...prev, userMsg]);
    if (!textToSend) setInput('');
    setLoading(true);

    try {
      const { data } = await api.post('/chat', { message: trimmed });
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          sender: 'assistant',
          text: data.answer,
          agent_used: data.agent_used,
          citations: data.citations || [],
          intervention_id: data.intervention_id,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
    } catch (err) {
      const msg =
        err?.status === 429
          ? 'Too many requests, please wait a moment.'
          : err?.message || 'Something went wrong.';
      setMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          sender: 'error',
          text: msg,
          retryText: trimmed,
          time: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const suggestions = SUGGESTED_BY_ROLE[role] || SUGGESTED_BY_ROLE.STUDENT;

  return (
    <div
      className={`flex flex-col bg-surface ${
        fullHeight ? 'h-[calc(100vh-180px)] rounded-card border border-border shadow-card' : 'h-full'
      }`}
    >
      {/* Header */}
      <div className="flex items-center justify-between border-b border-border px-5 py-4">
        <div className="flex items-center gap-3">
          <Logo size={28} variant="mark" />
          <div>
            <h2 className="text-sm font-semibold text-navy-900">RRR Assistant</h2>
            <p className="text-xs text-muted">Rules, attendance and marks</p>
          </div>
        </div>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            aria-label="Close assistant"
            className="rounded-control p-1.5 text-muted hover:bg-surface-tint hover:text-ink"
          >
            <X className="h-5 w-5" />
          </button>
        )}
      </div>

      {offline && (
        <div className="bg-warning/15 px-4 py-2 text-xs font-medium text-warning">
          You appear to be offline. Messages cannot be sent.
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 space-y-4 overflow-y-auto p-5" aria-live="polite">
        {messages.length === 0 && (
          <div className="space-y-3 pt-4">
            <p className="text-xs font-semibold uppercase tracking-wide text-muted">
              Suggested Questions
            </p>
            <div className="flex flex-wrap gap-2">
              {suggestions.map((q) => (
                <button
                  key={q}
                  type="button"
                  onClick={() => sendMessage(q)}
                  className="rounded-full border border-border bg-surface-tint px-3 py-1.5 text-xs text-navy-900 transition-colors hover:border-primary"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => {
          if (m.sender === 'user') {
            return (
              <div key={m.id} className="flex flex-col items-end">
                <div className="max-w-[85%] rounded-tl-2xl rounded-tr-2xl rounded-bl-2xl rounded-br-[4px] bg-navy-900 px-4 py-2.5 text-sm text-white">
                  {m.text}
                </div>
                <span className="mt-1 text-[11px] text-muted">{m.time}</span>
              </div>
            );
          }

          if (m.sender === 'error') {
            return (
              <div key={m.id} className="flex flex-col items-start">
                <div className="max-w-[85%] rounded-control border border-danger/30 bg-danger/5 px-4 py-2.5 text-sm text-danger">
                  <p>{m.text}</p>
                  <button
                    type="button"
                    onClick={() => sendMessage(m.retryText)}
                    className="mt-2 inline-flex items-center gap-1 text-xs font-semibold underline"
                  >
                    <RefreshCw className="h-3 w-3" />
                    Retry
                  </button>
                </div>
              </div>
            );
          }

          const isNotFound = m.text === 'Not found in official policy.';
          return (
            <div key={m.id} className="flex flex-col items-start space-y-1.5">
              <div
                className={`max-w-[85%] rounded-tl-2xl rounded-tr-2xl rounded-br-2xl rounded-bl-[4px] border px-4 py-2.5 text-sm ${
                  isNotFound
                    ? 'border-border bg-surface-tint text-muted'
                    : 'border-border bg-surface text-ink'
                }`}
              >
                {renderMarkdownLite(m.text)}
              </div>

              {m.citations?.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {m.citations.map((c, i) => (
                    <span
                      key={i}
                      className="inline-flex items-center gap-1 rounded-full bg-surface-tint px-2.5 py-0.5 text-[11px] font-medium text-navy-900"
                    >
                      <BookOpen className="h-3 w-3 text-primary" />
                      {c.document_name} · p.{c.page_number}
                    </span>
                  ))}
                </div>
              )}

              {m.intervention_id && (
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    if (onClose) onClose();
                    navigate('/faculty');
                  }}
                >
                  Review draft
                </Button>
              )}

              <div className="flex items-center gap-2 text-[11px] text-muted">
                <span>{m.time}</span>
                {m.agent_used && AGENT_LABELS[m.agent_used] && (
                  <span>· {AGENT_LABELS[m.agent_used]}</span>
                )}
              </div>
            </div>
          );
        })}

        {loading && (
          <div className="flex items-center gap-1.5 px-2 py-1">
            <span className="h-2 w-2 animate-bounce rounded-full bg-navy-900/40" />
            <span className="h-2 w-2 animate-bounce rounded-full bg-navy-900/40 [animation-delay:150ms]" />
            <span className="h-2 w-2 animate-bounce rounded-full bg-navy-900/40 [animation-delay:300ms]" />
          </div>
        )}
        <div ref={endRef} />
      </div>

      {/* Input bar */}
      <div className="border-t border-border p-4">
        <div className="flex items-end gap-2">
          <textarea
            ref={inputRef}
            rows={1}
            maxLength={1000}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about rules, attendance, or marks..."
            className="max-h-28 flex-1 resize-none rounded-control border border-border bg-surface-tint px-3 py-2.5 text-sm text-ink placeholder:text-muted focus:border-primary focus:outline-none"
          />
          <Button
            variant="primary"
            size="md"
            disabled={!input.trim() || loading || offline}
            onClick={() => sendMessage()}
            aria-label="Send message"
          >
            <ArrowUp className="h-4 w-4" />
          </Button>
        </div>
        <div className="mt-1 text-right text-[11px] text-muted">
          {input.length}/1000
        </div>
      </div>
    </div>
  );
}
