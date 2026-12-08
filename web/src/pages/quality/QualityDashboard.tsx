import { Link } from 'react-router-dom';
import { ClipboardList, FileText, Flag, Settings2, type LucideIcon } from 'lucide-react';
import { Card, ErrorBanner, InfoBanner, Loading, PageHeader, PlannedTag, Tag } from '../../components/ui';
import { api } from '../../lib/api';
import { fmtDateTime } from '../../lib/format';
import { useLoad } from '../../lib/useLoad';

/** Quality Inspector dashboard. Only Quality Rules is operational in phase 1. */
export function QualityDashboard() {
  const rules = useLoad(() => api.currentRules());
  return (
    <>
      <PageHeader title="Quality Inspector Dashboard" subtitle="Quality rules, flagged rolls and inspection reports" />
      <InfoBanner>Inspection results, flagged rolls and reports appear here once live inspection and grading are
        implemented in the next development phase. No inspection data is shown until then.</InfoBanner>
      <div className="grid-2">
        <Card title={<span className="row gap-sm"><Settings2 size={16} aria-hidden />Quality rules in use</span>}
          actions={<Link to="/quality/rules" className="btn btn-primary">Open quality rules</Link>}>
          {rules.error && <ErrorBanner message={rules.error} onRetry={rules.reload} />}
          {rules.loading && !rules.data ? <Loading /> : rules.data ? (
            <dl className="details">
              <dt>Version</dt><dd><b>{rules.data.version}</b></dd>
              <dt>In use since</dt><dd>{fmtDateTime(rules.data.start_date)}</dd>
              <dt>Saved by</dt><dd>{rules.data.created_by_name}</dd>
              <dt>Point rules</dt><dd>{rules.data.point_rules.length} size ranges</dd>
              <dt>Grades</dt><dd>{rules.data.grade_limits.map((g) => g.grade).join(', ')}</dd>
              <dt>Values</dt><dd>{rules.data.values_confirmed ? <Tag tone="success">Confirmed by the mill</Tag> : <Tag tone="review">Demonstration values</Tag>}</dd>
            </dl>
          ) : <p className="muted">No quality rules have been saved yet.</p>}
        </Card>
        <div className="stack">
          <Planned icon={Flag} title="Flagged Rolls" text="Rolls flagged for review (UC-23)." to="/quality/flagged" />
          <Planned icon={ClipboardList} title="Quality Review" text="Review flagged rolls and correct defect labels (UC-09, UC-10)." to="/quality/review" />
          <Planned icon={FileText} title="Inspection Reports" text="Roll reports and production figures (UC-08, UC-25)." to="/quality/reports" />
        </div>
      </div>
    </>
  );
}

function Planned({ icon: Icon, title, text, to }: { icon: LucideIcon; title: string; text: string; to: string }) {
  return (
    <Link to={to} className="card link-card">
      <div className="row gap-md align-start">
        <div className="soft-icon"><Icon size={18} aria-hidden /></div>
        <div className="grow"><div className="row space-between"><b>{title}</b><PlannedTag /></div><p className="muted small">{text}</p></div>
      </div>
    </Link>
  );
}
