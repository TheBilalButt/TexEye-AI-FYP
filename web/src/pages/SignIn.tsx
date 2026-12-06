import { useState, type FormEvent } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';
import { LogIn, ShieldCheck } from 'lucide-react';
import { ApiError } from '@texeye/shared';
import { Button, ErrorBanner, Field, InfoBanner, PasswordInput, TextInput } from '../components/ui';
import { LogoMark } from '../components/Logo';
import { HOME, useAuth } from '../lib/auth';

/** UC-07 Sign In (web) — office roles only. */
export function SignIn() {
  const { me, signIn, expired } = useAuth();
  const nav = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState<{ username?: string; password?: string }>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  if (me) return <Navigate to={HOME[me.role_name] ?? '/'} replace />;

  async function submit(e: FormEvent) {
    e.preventDefault();
    const errs: typeof errors = {};
    if (!username.trim()) errs.username = 'Enter your username.';
    if (!password) errs.password = 'Enter your password.';
    setErrors(errs); setFormError(null);
    if (Object.keys(errs).length) return;
    setBusy(true);
    try {
      const user = await signIn(username.trim(), password);
      nav(HOME[user.role_name] ?? '/', { replace: true });
    } catch (err) {
      setPassword('');
      setFormError(err instanceof ApiError ? err.message : 'Sign-in failed. Please try again.');
    } finally { setBusy(false); }
  }

  return (
    <div className="signin">
      <div className="signin-brand" aria-hidden>
        <div className="weave" />
        <div className="signin-brand-text">
          <LogoMark size={44} />
          <h2>TexEye AI</h2>
          <p>Fabric defect detection and quality management</p>
        </div>
      </div>
      <div className="signin-panel">
        <form className="signin-card" onSubmit={submit} noValidate>
          <div className="signin-head">
            <LogoMark size={32} />
            <div><h1>Sign in</h1><p className="muted">TexEye AI web application</p></div>
          </div>
          {expired && !formError && <InfoBanner>Your session has ended. Please sign in again.</InfoBanner>}
          {formError && <ErrorBanner message={formError} />}
          <Field label="Username" htmlFor="username" error={errors.username} required>
            <TextInput id="username" autoComplete="username" autoFocus value={username} invalid={!!errors.username}
              onChange={(e) => setUsername(e.target.value)} />
          </Field>
          <Field label="Password" htmlFor="password" error={errors.password} required>
            <PasswordInput id="password" autoComplete="current-password" value={password} invalid={!!errors.password}
              onChange={(e) => setPassword(e.target.value)} />
          </Field>
          <Button type="submit" variant="primary" icon={LogIn} loading={busy} className="block">
            {busy ? 'Signing in…' : 'Sign in'}
          </Button>
          <p className="signin-note"><ShieldCheck size={14} aria-hidden />
            Accounts are created by the Administrator. Floor Operators use the mobile app.</p>
        </form>
      </div>
    </div>
  );
}
