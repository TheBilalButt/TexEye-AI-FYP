import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { ChevronLeft, ChevronRight, PackagePlus, Search, SearchX } from 'lucide-react';
import { RollStatus, label } from '@texeye/shared';
import { Button, Card, EmptyState, ErrorBanner, Loading, PageHeader, Select } from '../../components/ui';
import { api } from '../../lib/api';
import { useLoad } from '../../lib/useLoad';
import { RollsTable } from './RollsTable';

const PAGE = 25;

/** Fabric roll inventory: search by roll code, article or lot; filter by lifecycle status. */
export function RollsList() {
  const nav = useNavigate();
  const [params, setParams] = useSearchParams();
  const [search, setSearch] = useState(params.get('q') ?? '');
  const status = params.get('status') ?? '';
  const page = Math.max(0, Number(params.get('page') ?? 0));
  const q = params.get('q') ?? '';

  useEffect(() => {
    const t = setTimeout(() => {
      const p = new URLSearchParams(params);
      if (search.trim()) p.set('q', search.trim()); else p.delete('q');
      if ((params.get('q') ?? '') !== search.trim()) { p.delete('page'); setParams(p, { replace: true }); }
    }, 250);
    return () => clearTimeout(t);
  }, [search]); // eslint-disable-line react-hooks/exhaustive-deps

  const set = (k: string, v: string) => { const p = new URLSearchParams(params); if (v) p.set(k, v); else p.delete(k); if (k !== 'page') p.delete('page'); setParams(p, { replace: true }); };
  const data = useLoad(() => api.rolls({ search: q || undefined, status: status || undefined, limit: PAGE, offset: page * PAGE }), [q, status, page]);
  const total = data.data?.total ?? 0;

  return (
    <>
      <PageHeader title="Fabric Rolls" subtitle="Registered rolls and their lifecycle status"
        actions={<Button variant="primary" icon={PackagePlus} onClick={() => nav('/inventory/register')}>Register fabric roll</Button>} />
      <Card pad={false}>
        <div className="toolbar">
          <div className="search">
            <Search size={16} aria-hidden />
            <input className="input" placeholder="Search roll code, article or lot" aria-label="Search rolls"
              value={search} onChange={(e) => setSearch(e.target.value)} />
          </div>
          <Select aria-label="Filter by status" value={status} onChange={(e) => set('status', e.target.value)}>
            <option value="">All statuses</option>
            {RollStatus.map((s) => <option key={s} value={s}>{label(s)}</option>)}
          </Select>
        </div>
        {data.error && <div className="pad"><ErrorBanner message={data.error} onRetry={data.reload} /></div>}
        {data.loading && !data.data ? <Loading /> : data.data && data.data.items.length === 0 ? (
          <EmptyState icon={SearchX} title={q || status ? 'No rolls match' : 'No fabric rolls registered yet'}
            text={q || status ? 'Change the search or the status filter.' : 'Registered rolls will appear here.'} />
        ) : data.data && (
          <>
            <RollsTable rows={data.data.items} />
            <div className="pager">
              <span className="muted small">{page * PAGE + 1}–{Math.min(total, (page + 1) * PAGE)} of {total}</span>
              <Button variant="ghost" icon={ChevronLeft} disabled={page === 0} onClick={() => set('page', String(page - 1))}>Previous</Button>
              <Button variant="ghost" icon={ChevronRight} disabled={(page + 1) * PAGE >= total} onClick={() => set('page', String(page + 1))}>Next</Button>
            </div>
          </>
        )}
      </Card>
    </>
  );
}
