import { AlertTriangle, BarChart3, Bell, FileText, Gauge, Ruler, ScrollText } from 'lucide-react';
import { DEFECT_RATE_UNIT } from '@texeye/shared';
import { Card, EmptyState, ErrorBanner, InfoBanner, Loading, PageHeader, PlannedTag, Stat } from '../../components/ui';
import { api } from '../../lib/api';
import { useLoad } from '../../lib/useLoad';

/**
 * UC-08 View Dashboard and Reports — phase 1 foundation.
 * Layout follows the approved sketch. Every figure stays empty ("—") until daily totals,
 * grading and reports exist (semester 8). No demonstration numbers are shown as real data.
 */
export function ProductionDashboard() {
  const { data, error, loading, reload } = useLoad(() => api.production());
  return (
    <>
      <PageHeader title="Production Dashboard" subtitle={<span className="row gap-sm">Inspections, metres checked and defects by period <PlannedTag /></span>} />
      {error && <ErrorBanner message={error} onRetry={reload} />}
      {loading && !data ? <Loading /> : (
        <>
          <InfoBanner>{data?.message ?? 'Production figures are produced by live inspection, which is not available yet.'}</InfoBanner>
          <div className="stats-grid four">
            <Stat icon={ScrollText} value="—" label="Rolls inspected" note="No inspection data yet" />
            <Stat icon={Ruler} value="—" label="Fabric length inspected (m)" note="No inspection data yet" />
            <Stat icon={AlertTriangle} value="—" label="Defects detected" note="No inspection data yet" />
            <Stat icon={Gauge} value="—" label={`Defect rate (${DEFECT_RATE_UNIT})`} note="Not a percentage" />
          </div>
          <div className="grid-2">
            <Card title={`Defects per 100 m by day`}>
              <EmptyState icon={BarChart3} title="No daily totals yet" text="Daily totals are recorded per machine when inspections end (UC-26)." />
            </Card>
            <Card title="Roll results">
              <EmptyState icon={Gauge} title="No graded rolls yet" text="Accepted, Rejected, Needs Review and Incomplete counts appear after grading (UC-22)." />
            </Card>
            <Card title="Recent inspection reports">
              <EmptyState icon={FileText} title="No reports yet" text="Roll reports are generated when an inspection is graded (UC-25)." />
            </Card>
            <Card title="Notifications">
              <EmptyState icon={Bell} title="No notifications" text="High defect rate notifications are sent when a machine’s daily rate exceeds the limit (UC-27)." />
            </Card>
          </div>
        </>
      )}
    </>
  );
}
