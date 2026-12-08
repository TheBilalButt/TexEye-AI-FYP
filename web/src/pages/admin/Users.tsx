import { useEffect, useMemo, useState, type FormEvent } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Search, ShieldCheck, UserPlus, UserX, Users as UsersIcon, X } from 'lucide-react';
import { ApiError, type RoleRow, type UserRow } from '@texeye/shared';
import {
  Button, Card, ConfirmDialog, EmptyState, ErrorBanner, Field, Loading, Modal, PageHeader, PasswordInput, Select, Tag, TextInput,
} from '../../components/ui';
import { api } from '../../lib/api';
import { useAuth } from '../../lib/auth';
import { useToast } from '../../lib/toast';
import { useLoad } from '../../lib/useLoad';

/** UC-05 Manage Users and Roles. */
export function Users() {
  const [params, setParams] = useSearchParams();
  const toast = useToast();
  const [search, setSearch] = useState('');
  const [debounced, setDebounced] = useState('');
  const roleFilter = params.get('role') ?? '';
  const statusFilter = params.get('status') ?? '';
  const [selected, setSelected] = useState<UserRow | null>(null);
  const creating = params.get('new') === '1';

  useEffect(() => { const t = setTimeout(() => setDebounced(search), 250); return () => clearTimeout(t); }, [search]);
  const roles = useLoad(() => api.roles());
  const users = useLoad(() => api.users({
    search: debounced || undefined, role_id: roleFilter ? Number(roleFilter) : undefined,
    active: statusFilter === '' ? undefined : statusFilter === 'active',
  }), [debounced, roleFilter, statusFilter]);

  const setParam = (k: string, v: string) => { const p = new URLSearchParams(params); if (v) p.set(k, v); else p.delete(k); setParams(p, { replace: true }); };

  return (
    <>
      <PageHeader title="User Management" subtitle="Create accounts, assign roles and deactivate users. Accounts are never deleted."
        actions={<Button variant="primary" icon={UserPlus} onClick={() => setParam('new', '1')}>Add user</Button>} />
      <Card pad={false}>
        <div className="toolbar">
          <div className="search">
            <Search size={16} aria-hidden />
            <input className="input" placeholder="Search name or username" aria-label="Search users" value={search}
              onChange={(e) => setSearch(e.target.value)} />
          </div>
          <Select aria-label="Filter by role" value={roleFilter} onChange={(e) => setParam('role', e.target.value)}>
            <option value="">All roles</option>
            {roles.data?.map((r) => <option key={r.role_id} value={r.role_id}>{r.name}</option>)}
          </Select>
          <Select aria-label="Filter by account status" value={statusFilter} onChange={(e) => setParam('status', e.target.value)}>
            <option value="">All statuses</option><option value="active">Active</option><option value="inactive">Deactivated</option>
          </Select>
        </div>
        {users.error && <div className="pad"><ErrorBanner message={users.error} onRetry={users.reload} /></div>}
        {users.loading && !users.data ? <Loading /> : users.data && users.data.length === 0 ? (
          <EmptyState icon={UsersIcon} title="No users match" text="Change the search or filters." />
        ) : users.data && (
          <div className="table-wrap">
            <table className="table">
              <thead><tr><th>Name</th><th>Username</th><th>Role</th><th>Status</th><th className="right">Actions</th></tr></thead>
              <tbody>
                {users.data.map((u) => (
                  <tr key={u.user_id}>
                    <td><b>{u.name}</b></td>
                    <td className="mono">{u.username}</td>
                    <td>{u.role_name}</td>
                    <td>{u.is_active ? <Tag tone="success" icon={ShieldCheck}>Active</Tag> : <Tag tone="neutral" icon={UserX}>Deactivated</Tag>}</td>
                    <td className="right"><Button variant="ghost" onClick={() => setSelected(u)}>View</Button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
      {creating && roles.data && (
        <CreateUser roles={roles.data} onClose={() => setParam('new', '')}
          onCreated={(u) => { setParam('new', ''); users.reload(); toast('success', `Account ${u.username} created as ${u.role_name}.`); }} />
      )}
      {selected && roles.data && (
        <UserDetail user={selected} roles={roles.data} onClose={() => setSelected(null)}
          onChanged={(u, msg) => { setSelected(u); users.reload(); toast('success', msg); }} />
      )}
    </>
  );
}

function CreateUser({ roles, onClose, onCreated }: { roles: RoleRow[]; onClose: () => void; onCreated: (u: UserRow) => void }) {
  const [f, setF] = useState({ name: '', username: '', password: '', confirm: '', role_id: '' });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const set = (k: keyof typeof f) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });

  async function submit(e: FormEvent) {
    e.preventDefault();
    const errs: Record<string, string> = {};
    if (f.name.trim().length < 2) errs.name = 'Enter the full name.';
    if (!/^[A-Za-z0-9._-]{3,50}$/.test(f.username.trim())) errs.username = '3–50 characters: letters, digits, dot, dash or underscore.';
    if (!f.password) errs.password = 'Enter a first password.';
    if (f.password !== f.confirm) errs.confirm = 'The passwords do not match.';
    if (!f.role_id) errs.role_id = 'Choose a role.';
    setErrors(errs); setFormError(null);
    if (Object.keys(errs).length) return;
    setBusy(true);
    try {
      onCreated(await api.createUser({ name: f.name.trim(), username: f.username.trim(), password: f.password, role_id: Number(f.role_id) }));
    } catch (err) {
      if (err instanceof ApiError) { setErrors(err.fieldErrors()); setFormError(err.message); }
      else setFormError('Could not create the account.');
    } finally { setBusy(false); }
  }

  return (
    <Modal title="Add user" onClose={onClose}
      footer={<><Button variant="ghost" onClick={onClose} data-close>Cancel</Button>
        <Button variant="primary" type="submit" form="create-user" loading={busy}>Create account</Button></>}>
      <form id="create-user" onSubmit={submit} noValidate className="form-grid">
        {formError && <ErrorBanner message={formError} />}
        <Field label="Full name" htmlFor="cu-name" error={errors.name} required>
          <TextInput id="cu-name" value={f.name} onChange={set('name')} invalid={!!errors.name} autoComplete="off" />
        </Field>
        <Field label="Username" htmlFor="cu-username" error={errors.username} required hint="Used to sign in. Cannot be reused.">
          <TextInput id="cu-username" value={f.username} onChange={set('username')} invalid={!!errors.username} autoComplete="off" />
        </Field>
        <Field label="Role" htmlFor="cu-role" error={errors.role_id} required hint="Each user has exactly one role.">
          <Select id="cu-role" value={f.role_id} onChange={set('role_id')} invalid={!!errors.role_id}>
            <option value="">Choose a role</option>
            {roles.map((r) => <option key={r.role_id} value={r.role_id}>{r.name}</option>)}
          </Select>
        </Field>
        <div className="grid-2 tight">
          <Field label="First password" htmlFor="cu-password" error={errors.password} required>
            <PasswordInput id="cu-password" value={f.password} onChange={set('password')} invalid={!!errors.password} autoComplete="new-password" />
          </Field>
          <Field label="Confirm password" htmlFor="cu-confirm" error={errors.confirm} required>
            <PasswordInput id="cu-confirm" value={f.confirm} onChange={set('confirm')} invalid={!!errors.confirm} autoComplete="new-password" />
          </Field>
        </div>
        <p className="muted small">Give the first password to the user privately. They can change it after signing in.</p>
      </form>
    </Modal>
  );
}

function UserDetail({ user, roles, onClose, onChanged }:
  { user: UserRow; roles: RoleRow[]; onClose: () => void; onChanged: (u: UserRow, msg: string) => void }) {
  const { me } = useAuth();
  const [roleId, setRoleId] = useState(String(user.role_id));
  const [confirm, setConfirm] = useState<'role' | 'deactivate' | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const isSelf = me?.user_id === user.user_id;
  const newRole = useMemo(() => roles.find((r) => String(r.role_id) === roleId), [roles, roleId]);
  useEffect(() => setRoleId(String(user.role_id)), [user]);

  async function run(kind: 'role' | 'deactivate') {
    setBusy(true); setError(null);
    try {
      if (kind === 'role') onChanged(await api.setRole(user.user_id, Number(roleId)), `${user.name} is now ${newRole?.name}.`);
      else onChanged(await api.deactivate(user.user_id), `${user.name} was deactivated.`);
      setConfirm(null);
    } catch (err) { setError(err instanceof ApiError ? err.message : 'The change was not saved.'); setConfirm(null); }
    finally { setBusy(false); }
  }

  return (
    <>
      <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
        <aside className="drawer" role="dialog" aria-modal="true" aria-label={`User ${user.name}`}>
          <div className="drawer-head">
            <div><h2>{user.name}</h2><p className="muted mono">{user.username}</p></div>
            <button className="icon-btn" aria-label="Close" onClick={onClose}><X size={18} /></button>
          </div>
          <div className="drawer-body">
            {error && <ErrorBanner message={error} />}
            <dl className="details">
              <dt>Role</dt><dd>{user.role_name}</dd>
              <dt>Status</dt><dd>{user.is_active ? <Tag tone="success" icon={ShieldCheck}>Active</Tag> : <Tag tone="neutral" icon={UserX}>Deactivated</Tag>}</dd>
              <dt>Signs in with</dt><dd>{user.role_name === 'Floor Operator' ? 'Mobile app' : 'Web application'}</dd>
            </dl>
            {user.is_active && (
              <Card title="Change role" className="flat">
                <Field label="Role" htmlFor="ud-role" hint={isSelf ? 'You cannot remove the Administrator role from your own account.' : 'The user is signed out and opens the new role’s home screen next time.'}>
                  <Select id="ud-role" value={roleId} onChange={(e) => setRoleId(e.target.value)} disabled={isSelf}>
                    {roles.map((r) => <option key={r.role_id} value={r.role_id}>{r.name}</option>)}
                  </Select>
                </Field>
                <Button variant="primary" disabled={isSelf || roleId === String(user.role_id)} onClick={() => setConfirm('role')}>Save role</Button>
              </Card>
            )}
            <Card title="Deactivate account" className="flat">
              {user.is_active ? (
                <>
                  <p className="muted small">The user can no longer sign in. Their name stays on earlier records.</p>
                  <Button variant="danger" icon={UserX} disabled={isSelf} onClick={() => setConfirm('deactivate')}>
                    {isSelf ? 'You cannot deactivate your own account' : 'Deactivate'}
                  </Button>
                </>
              ) : <p className="muted small">This account is deactivated. It is kept so that historical records keep their user.</p>}
            </Card>
          </div>
        </aside>
      </div>
      {confirm === 'role' && <ConfirmDialog title="Change role?" confirmLabel="Change role" busy={busy}
        text={<>Change <b>{user.name}</b> from {user.role_name} to <b>{newRole?.name}</b>?</>}
        onConfirm={() => run('role')} onCancel={() => setConfirm(null)} />}
      {confirm === 'deactivate' && <ConfirmDialog title="Deactivate account?" confirmLabel="Deactivate" danger busy={busy}
        text={<><b>{user.name}</b> will be signed out and will not be able to sign in again.</>}
        onConfirm={() => run('deactivate')} onCancel={() => setConfirm(null)} />}
    </>
  );
}
