/**
 * Exact internal status values (SRDS Table 5.6) with readable labels and tones.
 * The UI always shows a text label (and an icon) — never colour alone.
 */
import type { StatusTone } from './tokens';

export const RollStatus = ['Registered', 'InInspection', 'Inspected', 'Stored', 'Disposed'] as const;
export type RollStatus = (typeof RollStatus)[number];

export const InspectionStatus = ['Ready', 'Running', 'Ended', 'Cancelled'] as const;
export type InspectionStatus = (typeof InspectionStatus)[number];

export const ResultStatus = ['Accepted', 'Rejected', 'NeedsReview', 'Incomplete'] as const;
export type ResultStatus = (typeof ResultStatus)[number];

export const Severity = ['Minor', 'Major', 'Critical'] as const;
export type Severity = (typeof Severity)[number];

export const RoleName = ['Floor Operator', 'Quality Inspector', 'Production Manager', 'Inventory Manager', 'Administrator'] as const;
export type RoleName = (typeof RoleName)[number];

const LABELS: Record<string, string> = {
  InInspection: 'In Inspection',
  NeedsReview: 'Needs Review',
  StoppedEarly: 'Stopped Early',
  StatusChange: 'Status Change',
  ResultChange: 'Result Change',
  ReviewDecision: 'Review Decision',
  PlaceChange: 'Place Change',
};

export const label = (value: string | null | undefined): string => (value ? LABELS[value] ?? value : '—');

export const TONE: Record<string, StatusTone> = {
  // roll lifecycle
  Registered: 'neutral', InInspection: 'info', Inspected: 'neutral', Stored: 'success', Disposed: 'neutral',
  // inspection
  Ready: 'brand', Running: 'info', Ended: 'neutral', Cancelled: 'neutral',
  // result
  Accepted: 'success', Rejected: 'critical', NeedsReview: 'review', Incomplete: 'neutral',
  // severity
  Minor: 'minor', Major: 'major', Critical: 'critical',
};

export const toneOf = (value: string): StatusTone => TONE[value] ?? 'neutral';

export const DEFECT_RATE_UNIT = 'defects per 100 m';
