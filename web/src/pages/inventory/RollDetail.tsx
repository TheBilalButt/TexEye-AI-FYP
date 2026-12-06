import { useParams } from 'react-router-dom';
import { History, Printer, SearchX } from 'lucide-react';
import { Button, Card, EmptyState, ErrorBanner, Loading, PageHeader, StatusBadge } from '../../components/ui';
import { api } from '../../lib/api';
import { fmtDateTime, fmtNum } from '../../lib/format';
import { useLoad } from '../../lib/useLoad';
import { QrLabel } from './QrLabel';

/** Roll information, QR label, quality result (if any) and roll history. */
export function RollDetail() {
  const { code = '' } = useParams();
  const { data, error, loading, reload } = useLoad(() => api.roll(code), [code]);
  if (loading && !data) return <Loading />;
  if (error) return <><PageHeader title={code} /><Card><EmptyState icon={SearchX} title="Roll not found" text={error} action={<Button onClick={reload}>Try again</Button>} /></Card></>;
  if (!data) return null;
  return (
    <>
      <PageHeader title={data.roll_code} subtitle={<span className="row gap-sm"><StatusBadge value={data.status} /> Registered {fmtDateTime(data.added_at)}</span>}
        actions={<Button variant="secondary" icon={Printer} onClick={() => window.open(`/inventory/rolls/${data.roll_code}/label`, '_blank', 'noopener')}>Reprint label</Button>} />
      {error && <ErrorBanner message={error} />}
      <div className="grid-2">
        <Card title="Roll information">
          <dl className="details">
            <dt>Article number</dt><dd>{data.article_no}</dd>
            <dt>Lot number</dt><dd>{data.lot_no}</dd>
            <dt>Registered length</dt><dd className="num">{fmtNum(data.length_m)} m</dd>
            <dt>Fabric width</dt><dd className="num">{fmtNum(data.width_cm)} cm</dd>
            <dt>Lifecycle status</dt><dd><StatusBadge value={data.status} /></dd>
            <dt>Quality result</dt><dd>{data.result ? <StatusBadge value={data.result} /> : <span className="muted">No quality result yet — the roll has not been graded.</span>}</dd>
            <dt>Registered by</dt><dd>{data.added_by_name ?? '—'}</dd>
          </dl>
        </Card>
        <Card title="QR label"><QrLabel roll={data} /></Card>
      </div>
      <Card title={<span className="row gap-sm"><History size={16} aria-hidden />Roll history</span>}>
        {data.history.length === 0 ? <p className="muted">No history entries.</p> : (
          <ol className="timeline">
            {data.history.map((h) => (
              <li key={h.history_id}>
                <span className="dot" aria-hidden />
                <div>
                  <b>{h.type_label}</b>
                  <span className="muted"> · {h.old_value_label ? `${h.old_value_label} → ` : ''}{h.new_value_label ?? ''}</span>
                  <div className="muted small">{fmtDateTime(h.changed_at)}{h.changed_by_name ? ` · ${h.changed_by_name}` : ''}</div>
                </div>
              </li>
            ))}
          </ol>
        )}
      </Card>
    </>
  );
}
