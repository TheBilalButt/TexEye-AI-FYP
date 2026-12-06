import { Clock3 } from 'lucide-react';
import { Card, EmptyState, PageHeader, PlannedTag } from '../components/ui';

/** Honest placeholder for functionality that is planned for the next development phase. */
export function Planned({ title, useCase, text }: { title: string; useCase: string; text: string }) {
  return (
    <>
      <PageHeader title={title} subtitle={<span className="row gap-sm"><PlannedTag /> <span>{useCase}</span></span>} />
      <Card>
        <EmptyState icon={Clock3} title="Not available yet"
          text={<>{text} This screen will be connected when the feature is built in the next development phase.
            No data is shown here, because none is produced yet.</>} />
      </Card>
    </>
  );
}
