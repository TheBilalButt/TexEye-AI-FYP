import { Link, useNavigate } from 'react-router-dom';
import { Cpu, UserCheck, UserMinus, UserPlus, Users } from 'lucide-react';
import { Button, Card, ErrorBanner, Loading, PageHeader, PlannedTag, Stat } from '../../components/ui';
import { api } from '../../lib/api';
import { useLoad } from '../../lib/useLoad';

/** Administrator dashboard — all figures come from stored USER records. */
export function AdminDashboard() {
  const { data, error, loading, reload } = useLoad(() => api.userStats());
  const nav = useNavigate();
  return (
    <>
      <PageHeader title="Administrator Dashboard" subtitle="User accounts and roles"
        actions={<Button variant="primary" icon={UserPlus} onClick={() => nav('/admin/users?new=1')}>Add user</Button>} />
      {error && <ErrorBanner message={error} onRetry={reload} />}
      {loading && !data ? <Loading /> : data && (
        <>
          <div className="stats-grid three">
            <Stat icon={Users} value={data.total} label="Total users" />
            <Stat icon={UserCheck} value={data.active} label="Active users" />
            <Stat icon={UserMinus} value={data.deactivated} label="Deactivated users" note="Kept for history; never deleted" />
          </div>
          <div className="grid-2">
            <Card title="Active users by role" actions={<Link to="/admin/users" className="link">Manage users</Link>}>
              <ul className="bar-list">
                {data.active_by_role.map((r) => {
                  const max = Math.max(1, ...data.active_by_role.map((x) => x.count));
                  return (
                    <li key={r.role_id}>
                      <Link to={`/admin/users?role=${r.role_id}`} className="bar-row">
                        <span>{r.role_name}</span>
                        <span className="bar-track" aria-hidden><span className="bar-fill" style={{ width: `${(r.count / max) * 100}%` }} /></span>
                        <b>{r.count}</b>
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </Card>
            <Card title="Machines and hardware" actions={<PlannedTag />}>
              <div className="row gap-md align-start">
                <div className="soft-icon"><Cpu size={20} aria-hidden /></div>
                <div>
                  <p>Hardware set-up and calibration (UC-06) will be added with the camera and encoder integration.</p>
                  <p className="muted small">Inspection machine records already exist for development testing.</p>
                </div>
              </div>
            </Card>
          </div>
        </>
      )}
    </>
  );
}
