import { useEffect, useId, useRef, useState, type ButtonHTMLAttributes, type InputHTMLAttributes, type ReactNode, type SelectHTMLAttributes } from 'react';
import { AlertTriangle, CheckCircle2, CircleDashed, Clock3, Eye, EyeOff, Info, Loader2, PauseCircle, XCircle, type LucideIcon } from 'lucide-react';
import { label, toneOf } from '@texeye/shared';

/* ------------------------------------------------------------------ Button */
type Variant = 'primary' | 'secondary' | 'ghost' | 'danger';
export function Button({ variant = 'secondary', loading, icon: Icon, children, className = '', disabled, ...rest }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; loading?: boolean; icon?: LucideIcon }) {
  return (
    <button className={`btn btn-${variant} ${className}`} disabled={disabled || loading} aria-busy={loading || undefined} {...rest}>
      {loading ? <Loader2 size={16} className="spin" aria-hidden /> : Icon ? <Icon size={16} aria-hidden /> : null}
      <span>{children}</span>
    </button>
  );
}

/* ------------------------------------------------------------------ Form fields */
export function Field({ label: text, error, hint, children, htmlFor, required }:
  { label: string; error?: string; hint?: string; children: ReactNode; htmlFor: string; required?: boolean }) {
  return (
    <div className={`field ${error ? 'has-error' : ''}`}>
      <label htmlFor={htmlFor}>{text}{required && <span className="req" aria-hidden> *</span>}</label>
      {children}
      {error ? <p className="field-error" id={`${htmlFor}-err`} role="alert">{error}</p>
        : hint ? <p className="field-hint" id={`${htmlFor}-hint`}>{hint}</p> : null}
    </div>
  );
}

export function TextInput({ invalid, ...rest }: InputHTMLAttributes<HTMLInputElement> & { invalid?: boolean }) {
  return <input className="input" aria-invalid={invalid || undefined}
    aria-describedby={rest.id ? (invalid ? `${rest.id}-err` : `${rest.id}-hint`) : undefined} {...rest} />;
}

export function PasswordInput({ invalid, ...rest }: InputHTMLAttributes<HTMLInputElement> & { invalid?: boolean }) {
  const [show, setShow] = useState(false);
  return (
    <div className="input-wrap">
      <input className="input" type={show ? 'text' : 'password'} aria-invalid={invalid || undefined}
        aria-describedby={rest.id && invalid ? `${rest.id}-err` : undefined} {...rest} />
      <button type="button" className="input-affix" onClick={() => setShow((s) => !s)}
        aria-label={show ? 'Hide password' : 'Show password'} aria-pressed={show}>
        {show ? <EyeOff size={18} /> : <Eye size={18} />}
      </button>
    </div>
  );
}

export function Select({ invalid, children, ...rest }: SelectHTMLAttributes<HTMLSelectElement> & { invalid?: boolean }) {
  return <select className="input select" aria-invalid={invalid || undefined} {...rest}>{children}</select>;
}

/* ------------------------------------------------------------------ Status badge: text + icon, never colour alone */
const ICON: Record<string, LucideIcon> = {
  Accepted: CheckCircle2, Stored: CheckCircle2, Rejected: XCircle, Critical: XCircle, NeedsReview: AlertTriangle,
  Major: AlertTriangle, Minor: Info, Running: Loader2, InInspection: Loader2, Ready: Clock3, Registered: CircleDashed,
  Cancelled: PauseCircle, Incomplete: CircleDashed, Inspected: CheckCircle2, Ended: CheckCircle2, Disposed: XCircle,
};
export function StatusBadge({ value, text }: { value: string; text?: string }) {
  const Icon = ICON[value] ?? CircleDashed;
  return <span className={`badge tone-${toneOf(value)}`}><Icon size={13} aria-hidden />{text ?? label(value)}</span>;
}
export function Tag({ tone = 'neutral', children, icon: Icon }: { tone?: string; children: ReactNode; icon?: LucideIcon }) {
  return <span className={`badge tone-${tone}`}>{Icon && <Icon size={13} aria-hidden />}{children}</span>;
}

/* ------------------------------------------------------------------ Layout pieces */
export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: ReactNode; actions?: ReactNode }) {
  return (
    <header className="page-header">
      <div><h1>{title}</h1>{subtitle && <p className="muted">{subtitle}</p>}</div>
      {actions && <div className="page-actions">{actions}</div>}
    </header>
  );
}

export function Card({ title, actions, children, className = '', pad = true }:
  { title?: ReactNode; actions?: ReactNode; children: ReactNode; className?: string; pad?: boolean }) {
  return (
    <section className={`card ${className}`}>
      {(title || actions) && <div className="card-head">{title && <h2>{title}</h2>}{actions}</div>}
      <div className={pad ? 'card-body' : ''}>{children}</div>
    </section>
  );
}

export function Stat({ icon: Icon, value, label: text, unit, note }:
  { icon: LucideIcon; value: ReactNode; label: string; unit?: string; note?: string }) {
  return (
    <div className="stat">
      <div className="stat-icon"><Icon size={18} aria-hidden /></div>
      <div className="stat-value">{value}{unit && <span className="stat-unit">{unit}</span>}</div>
      <div className="stat-label">{text}</div>
      {note && <div className="stat-note">{note}</div>}
    </div>
  );
}

export function EmptyState({ icon: Icon, title, text, action }: { icon: LucideIcon; title: string; text?: ReactNode; action?: ReactNode }) {
  return (
    <div className="empty">
      <div className="empty-icon"><Icon size={22} aria-hidden /></div>
      <p className="empty-title">{title}</p>
      {text && <p className="muted">{text}</p>}
      {action}
    </div>
  );
}

export function Loading({ text = 'Loading…' }: { text?: string }) {
  return <div className="loading" role="status"><Loader2 size={18} className="spin" aria-hidden />{text}</div>;
}

export function ErrorBanner({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="banner banner-error" role="alert">
      <AlertTriangle size={18} aria-hidden /><span>{message}</span>
      {onRetry && <Button variant="ghost" onClick={onRetry}>Try again</Button>}
    </div>
  );
}

export function InfoBanner({ children, tone = 'info' }: { children: ReactNode; tone?: 'info' | 'review' }) {
  return <div className={`banner banner-${tone}`} role="note"><Info size={18} aria-hidden /><div>{children}</div></div>;
}

/** Marks a part of the interface that is planned for the next phase. It never pretends to work. */
export function PlannedTag() { return <Tag tone="neutral" icon={Clock3}>Next phase</Tag>; }

/* ------------------------------------------------------------------ Dialogs */
export function Modal({ title, onClose, children, footer, width = 520 }:
  { title: string; onClose: () => void; children: ReactNode; footer?: ReactNode; width?: number }) {
  const id = useId();
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const prev = document.activeElement as HTMLElement | null;
    const first = ref.current?.querySelector<HTMLElement>('input, select, textarea, button:not([data-close])');
    (first ?? ref.current)?.focus();
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
      if (e.key === 'Tab' && ref.current) {                       // keep keyboard focus inside the dialog
        const els = Array.from(ref.current.querySelectorAll<HTMLElement>('button, input, select, textarea, a[href]'))
          .filter((el) => !el.hasAttribute('disabled'));
        if (!els.length) return;
        const [a, b] = [els[0], els[els.length - 1]];
        if (e.shiftKey && document.activeElement === a) { e.preventDefault(); b.focus(); }
        else if (!e.shiftKey && document.activeElement === b) { e.preventDefault(); a.focus(); }
      }
    };
    document.addEventListener('keydown', onKey);
    return () => { document.removeEventListener('keydown', onKey); prev?.focus(); };
  }, [onClose]);
  return (
    <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal" role="dialog" aria-modal="true" aria-labelledby={id} style={{ maxWidth: width }} ref={ref} tabIndex={-1}>
        <div className="modal-head"><h2 id={id}>{title}</h2></div>
        <div className="modal-body">{children}</div>
        {footer && <div className="modal-foot">{footer}</div>}
      </div>
    </div>
  );
}

export function ConfirmDialog({ title, text, confirmLabel, danger, busy, onConfirm, onCancel }:
  { title: string; text: ReactNode; confirmLabel: string; danger?: boolean; busy?: boolean; onConfirm: () => void; onCancel: () => void }) {
  return (
    <Modal title={title} onClose={onCancel} width={440}
      footer={<>
        <Button variant="ghost" onClick={onCancel} data-close>Cancel</Button>
        <Button variant={danger ? 'danger' : 'primary'} loading={busy} onClick={onConfirm}>{confirmLabel}</Button>
      </>}>
      <div className="muted-strong">{text}</div>
    </Modal>
  );
}
