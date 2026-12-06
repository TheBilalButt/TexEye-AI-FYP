import { Link, useNavigate } from 'react-router-dom';
import { Archive, Boxes, CircleDashed, Loader2, PackagePlus, Rows3, Trash2 } from 'lucide-react';
import { Button, Card, EmptyState, ErrorBanner, Loading, PageHeader, Stat } from '../../components/ui';
import { api } from '../../lib/api';
import { useLoad } from '../../lib/useLoad';
import { RollsTable } from './RollsTable';

const ICONS = { Registered: CircleDashed, InInspection: Loader2, Inspected: Boxes, Stored: Archive, Disposed: Trash2 } as const;

/** Inventory Manager dashboard — figures from stored FABRIC_ROLL records. */
export function InventoryDashboard() {
  const nav = useNavigate();
  const stats = useLoad(() => api.rollStats());
  const recent = useLoad(() => api.rolls({ limit: 8 }));
  return (
    <>
      <PageHeader title="Inventory Dashboard" subtitle="Fabric rolls registered for inspection"
        actions={<Button variant="primary" icon={PackagePlus} onClick={() => nav('/inventory/register')}>Register fabric roll</Button>} />
      {stats.error && <ErrorBanner message={stats.error} onRetry={stats.reload} />}
      {stats.loading && !stats.data ? <Loading /> : stats.data && (
        <div className="stats-grid five">
          {stats.data.by_status.map((s) => (
            <Stat key={s.status} icon={ICONS[s.status as keyof typeof ICONS] ?? Rows3} value={s.count} label={s.status_label}
              note={s.status === 'Stored' || s.status === 'Disposed' ? 'Storage and scrap: next phase' : undefined} />
          ))}
        </div>
      )}
      <Card title="Recently registered" pad={false} actions={<Link className="link" to="/inventory/rolls">View all rolls</Link>}>
        {recent.error && <div className="pad"><ErrorBanner message={recent.error} onRetry={recent.reload} /></div>}
        {recent.loading && !recent.data ? <Loading /> : recent.data && recent.data.items.length === 0 ? (
          <EmptyState icon={PackagePlus} title="No fabric rolls registered yet"
            text="Register the first roll to generate its unique code and printable QR label."
            action={<Button variant="primary" icon={PackagePlus} onClick={() => nav('/inventory/register')}>Register fabric roll</Button>} />
        ) : recent.data && <RollsTable rows={recent.data.items} />}
      </Card>
    </>
  );
}
