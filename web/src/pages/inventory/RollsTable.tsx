import { Link } from 'react-router-dom';
import type { Roll } from '@texeye/shared';
import { StatusBadge } from '../../components/ui';
import { fmtDateTime, fmtNum } from '../../lib/format';

export function RollsTable({ rows }: { rows: Roll[] }) {
  return (
    <div className="table-wrap">
      <table className="table">
        <thead>
          <tr><th>Roll code</th><th>Article</th><th>Lot</th><th className="right">Length (m)</th>
            <th className="right">Width (cm)</th><th>Status</th><th>Quality result</th><th>Registered</th></tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.roll_id}>
              <td><Link className="link mono" to={`/inventory/rolls/${r.roll_code}`}>{r.roll_code}</Link></td>
              <td>{r.article_no}</td>
              <td>{r.lot_no}</td>
              <td className="right num">{fmtNum(r.length_m)}</td>
              <td className="right num">{fmtNum(r.width_cm)}</td>
              <td><StatusBadge value={r.status} /></td>
              <td>{r.result ? <StatusBadge value={r.result} /> : <span className="muted small">None yet</span>}</td>
              <td className="muted small">{fmtDateTime(r.added_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
