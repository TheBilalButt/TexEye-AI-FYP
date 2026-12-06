import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { KeyRound } from 'lucide-react';
import { ApiError } from '@texeye/shared';
import { Button, Card, ErrorBanner, Field, PageHeader, PasswordInput } from '../../components/ui';
import { api } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import { useToast } from '../../lib/toast';
import { useLoad } from '../../lib/useLoad';

/** UC-29 Change Password. */
export function ChangePassword() {
  const { me } = useAuth();
  const nav = useNavigate();
  const toast = useToast();
  const meta = useLoad(() => api.meta());
  const min = meta.data?.password_min_length ?? 8;
  const [f, setF] = useState({ current: '', next: '', confirm: '' });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault();
    const errs: Record<string, string> = {};
    if (!f.current) errs.current_password = 'Enter your current password.';
    if (f.next.length < min) errs.new_password = `Use at least ${min} characters.`;
    if (f.next !== f.confirm) errs.confirm_password = 'The new passwords do not match.';
    setErrors(errs); setFormError(null);
    if (Object.keys(errs).length) return;
    setBusy(true);
    try {
      await api.changePassword(f.current, f.next, f.confirm);
      setF({ current: '', next: '', confirm: '' });
      toast('success', 'Your password has been changed. Other signed-in devices were signed out.');
    } catch (err) {
      if (err instanceof ApiError) { setErrors(err.fieldErrors()); setFormError(err.message); }
      else setFormError('The password was not changed.');
    } finally { setBusy(false); }
  }

  return (
    <>
      <PageHeader title="Change Password" subtitle={me ? `${me.name} · ${me.username}` : undefined} />
      <Card className="narrow">
        <form onSubmit={submit} noValidate className="form-grid">
          {formError && <ErrorBanner message={formError} />}
          <Field label="Current password" htmlFor="cp-current" error={errors.current_password} required>
            <PasswordInput id="cp-current" autoComplete="current-password" value={f.current} onChange={set('current')} invalid={!!errors.current_password} />
          </Field>
          <Field label="New password" htmlFor="cp-new" error={errors.new_password} hint={`At least ${min} characters, different from your username.`} required>
            <PasswordInput id="cp-new" autoComplete="new-password" value={f.next} onChange={set('next')} invalid={!!errors.new_password} />
          </Field>
          <Field label="Confirm new password" htmlFor="cp-confirm" error={errors.confirm_password} required>
            <PasswordInput id="cp-confirm" autoComplete="new-password" value={f.confirm} onChange={set('confirm')} invalid={!!errors.confirm_password} />
          </Field>
          <div className="row gap-sm justify-end">
            <Button variant="ghost" type="button" onClick={() => nav(-1)}>Cancel</Button>
            <Button variant="primary" type="submit" icon={KeyRound} loading={busy}>Change password</Button>
          </div>
        </form>
      </Card>
    </>
  );
}
