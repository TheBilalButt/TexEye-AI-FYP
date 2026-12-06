import { useEffect, useMemo, useState } from 'react';
import { History, Plus, RotateCcw, Save, Trash2, X } from 'lucide-react';
import { ApiError, Severity, type DefectTypes, type QualityRules as Rules, type QualityRulesInput } from '@texeye/shared';
import {
  Button, Card, ConfirmDialog, ErrorBanner, Field, InfoBanner, Loading, PageHeader, Select, StatusBadge, Tag, TextInput,
} from '../../components/ui';
import { api } from '../../lib/api';
import { fmtDateTime } from '../../lib/format';
import { useToast } from '../../lib/toast';
import { useLoad } from '../../lib/useLoad';

interface Row { key: number; defect_type_id: number; min_size_cm: string; max_size_cm: string; severity: string; points: string }
interface Grade { key: number; grade: string; max_points_per_100m: string }
interface Draft {
  rows: Row[]; grades: Grade[];
  min_confidence: string; borderline_range: string; alert_severity: string; max_defect_rate: string; length_margin_m: string;
}
let k = 0;
const nk = () => ++k;

function toDraft(r: Rules): Draft {
  return {
    rows: r.point_rules.map((p) => ({ key: nk(), defect_type_id: p.defect_type_id, min_size_cm: p.min_size_cm, max_size_cm: p.max_size_cm, severity: p.severity, points: String(p.points) })),
    grades: r.grade_limits.map((g) => ({ key: nk(), grade: g.grade, max_points_per_100m: g.max_points_per_100m })),
    min_confidence: r.min_confidence, borderline_range: r.borderline_range, alert_severity: r.alert_severity,
    max_defect_rate: r.max_defect_rate, length_margin_m: r.length_margin_m,
  };
}
const blankDraft = (): Draft => ({ rows: [], grades: [{ key: nk(), grade: 'A', max_points_per_100m: '' }], min_confidence: '', borderline_range: '', alert_severity: 'Critical', max_defect_rate: '', length_margin_m: '' });
const NUM = /^-?\d+(\.\d+)?$/;

/** UC-11 Configure Quality Rules: every save creates a new version; earlier versions stay unchanged. */
export function QualityRules() {
  const toast = useToast();
  const types = useLoad(() => api.defectTypes());
  const current = useLoad(() => api.currentRules());
  const versions = useLoad(() => api.ruleVersions());
  const [viewing, setViewing] = useState<Rules | null>(null);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => { if (current.data !== null || !current.loading) setDraft(current.data ? toDraft(current.data) : blankDraft()); }, [current.data, current.loading]);
  const original = useMemo(() => (current.data ? JSON.stringify(strip(toDraft(current.data))) : ''), [current.data]);
  const dirty = !!draft && JSON.stringify(strip(draft)) !== original;
  const nextVersion = (current.data?.version ?? 0) + 1;

  useEffect(() => {
    const warn = (e: BeforeUnloadEvent) => { if (dirty) { e.preventDefault(); } };
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [dirty]);

  if ((types.loading && !types.data) || (current.loading && !draft)) return <Loading />;
  if (types.error || current.error) return <ErrorBanner message={types.error ?? current.error ?? ''} onRetry={() => { types.reload(); current.reload(); }} />;
  if (!draft || !types.data) return null;

  const upd = (patch: Partial<Draft>) => setDraft({ ...draft, ...patch });
  const updRow = (key: number, patch: Partial<Row>) => upd({ rows: draft.rows.map((r) => (r.key === key ? { ...r, ...patch } : r)) });
  const updGrade = (key: number, patch: Partial<Grade>) => upd({ grades: draft.grades.map((g) => (g.key === key ? { ...g, ...patch } : g)) });
  const err = (f: string) => errors[f];

  function clientCheck(): Record<string, string> {
    const e: Record<string, string> = {};
    const num = (v: string, f: string) => { if (!NUM.test(v.trim())) e[f] = 'Enter a number.'; };
    num(draft!.min_confidence, 'min_confidence'); num(draft!.borderline_range, 'borderline_range');
    num(draft!.max_defect_rate, 'max_defect_rate'); num(draft!.length_margin_m, 'length_margin_m');
    draft!.rows.forEach((r, i) => {
      num(r.min_size_cm, `point_rules[${i}].min_size_cm`); num(r.max_size_cm, `point_rules[${i}].max_size_cm`);
      if (!/^-?\d+$/.test(r.points.trim())) e[`point_rules[${i}].points`] = 'Whole number.';
    });
    draft!.grades.forEach((g, i) => num(g.max_points_per_100m, `grade_limits[${i}].max_points_per_100m`));
    return e;
  }

  function startSave() {
    const e = clientCheck();
    setErrors(e); setFormError(Object.keys(e).length ? 'Some values are missing or not numbers.' : null);
    if (!Object.keys(e).length) setConfirm(true);
  }

  async function save() {
    setBusy(true);
    const body: QualityRulesInput = {
      base_version: current.data?.version ?? null,
      point_rules: draft!.rows.map((r) => ({ defect_type_id: r.defect_type_id, min_size_cm: r.min_size_cm.trim(), max_size_cm: r.max_size_cm.trim(), severity: r.severity, points: Number(r.points) })),
      grade_limits: draft!.grades.map((g) => ({ grade: g.grade.trim(), max_points_per_100m: g.max_points_per_100m.trim() })),
      min_confidence: draft!.min_confidence.trim(), borderline_range: draft!.borderline_range.trim(), alert_severity: draft!.alert_severity,
      max_defect_rate: draft!.max_defect_rate.trim(), length_margin_m: draft!.length_margin_m.trim(),
    };
    try {
      const saved = await api.saveRules(body);
      setConfirm(false); setErrors({}); setFormError(null);
      current.setData(saved); versions.reload();
      toast('success', saved.version > 1
        ? `Quality rules version ${saved.version} saved and now in use. Version ${saved.version - 1} is kept unchanged.`
        : 'Quality rules version 1 saved and now in use.');
    } catch (e) {
      setConfirm(false);
      if (e instanceof ApiError) { setErrors(e.fieldErrors()); setFormError(e.message); }
      else setFormError('The rules were not saved.');
    } finally { setBusy(false); }
  }

  return (
    <>
      <PageHeader title="Quality Rules"
        subtitle={current.data ? <>Version <b>{current.data.version}</b> in use since {fmtDateTime(current.data.start_date)} · saved by {current.data.created_by_name}</> : 'No version saved yet'}
        actions={<>
          <Button variant="ghost" icon={RotateCcw} disabled={!dirty} onClick={() => { setDraft(current.data ? toDraft(current.data) : blankDraft()); setErrors({}); setFormError(null); }}>Discard changes</Button>
          <Button variant="primary" icon={Save} disabled={!dirty} onClick={startSave}>Save as version {nextVersion}</Button>
        </>} />
      {!types.data.values_confirmed && (
        <InfoBanner tone="review"><b>Demonstration values.</b> Defect types, size ranges, points and grade limits are configurable
          examples. They are not approved textile mill standards and must be confirmed with the mill’s quality department.</InfoBanner>
      )}
      {formError && <ErrorBanner message={formError} />}
      <div className="rules-layout">
        <div className="stack">
          <Card title="Detection and alerts">
            <div className="grid-4">
              <NumField id="min_confidence" label="Minimum AI confidence" hint="0 to 1" value={draft.min_confidence} error={err('min_confidence')} onChange={(v) => upd({ min_confidence: v })} />
              <Field label="Alert severity" htmlFor="alert_severity" error={err('alert_severity')} hint="Lowest severity that raises an alert">
                <Select id="alert_severity" value={draft.alert_severity} onChange={(e) => upd({ alert_severity: e.target.value })}>
                  {Severity.map((s) => <option key={s} value={s}>{s}</option>)}
                </Select>
              </Field>
              <NumField id="max_defect_rate" label="Maximum defect rate" hint="defects per 100 m" value={draft.max_defect_rate} error={err('max_defect_rate')} onChange={(v) => upd({ max_defect_rate: v })} />
              <NumField id="length_margin_m" label="Length margin" hint="metres" value={draft.length_margin_m} error={err('length_margin_m')} onChange={(v) => upd({ length_margin_m: v })} />
            </div>
          </Card>

          <Card title="Grade limits" actions={<Button variant="ghost" icon={Plus} onClick={() => upd({ grades: [...draft.grades, { key: nk(), grade: '', max_points_per_100m: '' }] })}>Add grade</Button>}>
            <p className="muted small">List grades from best to worst. Each limit is the maximum points per 100 m and must be higher than the one above it.</p>
            <div className="table-wrap">
              <table className="table compact grade-table">
                <thead><tr><th>Grade</th><th>Max points per 100 m</th><th><span className="sr-only">Remove</span></th></tr></thead>
                <tbody>
                  {draft.grades.map((g, i) => (
                    <tr key={g.key}>
                      <Cell f={`grade_limits[${i}].grade`} errors={errors}>
                        <TextInput aria-label={`Grade ${i + 1} name`} value={g.grade} maxLength={10} invalid={!!err(`grade_limits[${i}].grade`)}
                          onChange={(e) => updGrade(g.key, { grade: e.target.value })} />
                      </Cell>
                      <Cell f={`grade_limits[${i}].max_points_per_100m`} errors={errors}>
                        <TextInput aria-label={`Grade ${g.grade || i + 1} maximum points per 100 m`} inputMode="decimal" value={g.max_points_per_100m}
                          invalid={!!err(`grade_limits[${i}].max_points_per_100m`)} onChange={(e) => updGrade(g.key, { max_points_per_100m: e.target.value })} />
                      </Cell>
                      <td className="right">
                        <button className="icon-btn danger" aria-label={`Remove grade ${g.grade}`} disabled={draft.grades.length === 1}
                          onClick={() => upd({ grades: draft.grades.filter((x) => x.key !== g.key) })}><Trash2 size={16} /></button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="w-sm">
              <NumField id="borderline_range" label="Borderline range" hint="points per 100 m either side of a limit" value={draft.borderline_range} error={err('borderline_range')} onChange={(v) => upd({ borderline_range: v })} />
            </div>
            {err('grade_limits') && <p className="field-error">{err('grade_limits')}</p>}
          </Card>

          <PointRules types={types.data} rows={draft.rows} errors={errors}
            onChange={(rows) => upd({ rows })} onRow={updRow} />
        </div>

        <aside>
          <Card title={<span className="row gap-sm"><History size={16} aria-hidden />Versions</span>} pad={false}>
            {versions.data?.length ? (
              <ul className="version-list">
                {versions.data.map((v) => (
                  <li key={v.version}>
                    <button onClick={() => api.ruleVersion(v.version).then(setViewing).catch((e) => toast('error', e instanceof ApiError ? e.message : 'Could not open this version.'))}>
                      <span className="row space-between"><b>Version {v.version}</b>{v.version === current.data?.version && <Tag tone="success">In use</Tag>}</span>
                      <span className="muted small">{fmtDateTime(v.start_date)} · {v.created_by_name}</span>
                    </button>
                  </li>
                ))}
              </ul>
            ) : <p className="pad muted small">No versions yet.</p>}
            <p className="pad muted small">Earlier versions are kept unchanged so that every result can show the rules it was graded with.</p>
          </Card>
        </aside>
      </div>

      {confirm && <ConfirmDialog title={`Save as version ${nextVersion}?`} confirmLabel={`Save version ${nextVersion}`} busy={busy}
        text={<>The new version is used for grading from now on. {current.data ? <>Version {current.data.version} is kept unchanged.</> : null}</>}
        onConfirm={save} onCancel={() => setConfirm(false)} />}
      {viewing && <VersionView rules={viewing} onClose={() => setViewing(null)} />}
    </>
  );
}

function strip(d: Draft) {
  return { ...d, rows: d.rows.map(({ key: _k, ...r }) => r), grades: d.grades.map(({ key: _k, ...g }) => g) };
}

function NumField({ id, label, hint, value, error, onChange }: { id: string; label: string; hint?: string; value: string; error?: string; onChange: (v: string) => void }) {
  return (
    <Field label={label} htmlFor={id} error={error} hint={hint}>
      <TextInput id={id} inputMode="decimal" value={value} onChange={(e) => onChange(e.target.value)} invalid={!!error} />
    </Field>
  );
}

function PointRules({ types, rows, errors, onChange, onRow }:
  { types: DefectTypes; rows: Row[]; errors: Record<string, string>; onChange: (rows: Row[]) => void; onRow: (key: number, p: Partial<Row>) => void }) {
  const unused = types.items.filter((t) => !rows.some((r) => r.defect_type_id === t.defect_type_id));
  const [adding, setAdding] = useState('');
  return (
    <Card title="Point rules by defect type and size"
      actions={unused.length > 0 && (
        <div className="row gap-sm">
          <Select aria-label="Defect type to add" value={adding} onChange={(e) => setAdding(e.target.value)}>
            <option value="">Add defect type…</option>
            {unused.map((t) => <option key={t.defect_type_id} value={t.defect_type_id}>{t.name}</option>)}
          </Select>
          <Button variant="ghost" icon={Plus} disabled={!adding} onClick={() => {
            onChange([...rows, { key: nk(), defect_type_id: Number(adding), min_size_cm: '0', max_size_cm: '', severity: 'Minor', points: '1' }]); setAdding('');
          }}>Add</Button>
        </div>
      )}>
      <p className="muted small">Size ranges run from the minimum (included) up to the maximum (not included) and must not overlap within a defect type.
        Defect types are reference data known to the AI model and are not edited here.</p>
      {types.items.filter((t) => rows.some((r) => r.defect_type_id === t.defect_type_id)).map((t) => (
        <div key={t.defect_type_id} className="type-group">
          <div className="row space-between"><h3>{t.name}</h3>
            <Button variant="ghost" icon={Plus} onClick={() => {
              const last = [...rows].reverse().find((r) => r.defect_type_id === t.defect_type_id);
              const idx = rows.lastIndexOf(last!);
              const next = [...rows]; next.splice(idx + 1, 0, { key: nk(), defect_type_id: t.defect_type_id, min_size_cm: last?.max_size_cm ?? '0', max_size_cm: '', severity: 'Minor', points: '1' });
              onChange(next);
            }}>Add size range</Button>
          </div>
          <div className="table-wrap">
            <table className="table compact">
              <thead><tr><th>From (cm)</th><th>To (cm)</th><th>Severity</th><th>Points</th><th><span className="sr-only">Remove</span></th></tr></thead>
              <tbody>
                {rows.map((r, i) => r.defect_type_id !== t.defect_type_id ? null : (
                  <tr key={r.key}>
                    <Cell f={`point_rules[${i}].min_size_cm`} errors={errors}><TextInput aria-label={`${t.name} from cm`} inputMode="decimal" value={r.min_size_cm} invalid={!!errors[`point_rules[${i}].min_size_cm`]} onChange={(e) => onRow(r.key, { min_size_cm: e.target.value })} /></Cell>
                    <Cell f={`point_rules[${i}].max_size_cm`} errors={errors}><TextInput aria-label={`${t.name} to cm`} inputMode="decimal" value={r.max_size_cm} invalid={!!errors[`point_rules[${i}].max_size_cm`]} onChange={(e) => onRow(r.key, { max_size_cm: e.target.value })} /></Cell>
                    <Cell f={`point_rules[${i}].severity`} errors={errors}>
                      <div className="row gap-sm">
                        <Select aria-label={`${t.name} severity`} value={r.severity} onChange={(e) => onRow(r.key, { severity: e.target.value })}>
                          {Severity.map((s) => <option key={s} value={s}>{s}</option>)}
                        </Select>
                        <StatusBadge value={r.severity} />
                      </div>
                    </Cell>
                    <Cell f={`point_rules[${i}].points`} errors={errors}><TextInput aria-label={`${t.name} points`} inputMode="numeric" value={r.points} invalid={!!errors[`point_rules[${i}].points`]} onChange={(e) => onRow(r.key, { points: e.target.value })} /></Cell>
                    <td className="right"><button className="icon-btn danger" aria-label={`Remove ${t.name} range`} onClick={() => onChange(rows.filter((x) => x.key !== r.key))}><X size={16} /></button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ))}
      {rows.length === 0 && <p className="muted">No point rules yet. Add a defect type to start.</p>}
      {errors.point_rules && <p className="field-error">{errors.point_rules}</p>}
    </Card>
  );
}

function Cell({ f, errors, children }: { f: string; errors: Record<string, string>; children: React.ReactNode }) {
  return <td>{children}{errors[f] && <div className="field-error small">{errors[f]}</div>}</td>;
}

function VersionView({ rules, onClose }: { rules: Rules; onClose: () => void }) {
  return (
    <div className="overlay" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <aside className="drawer wide" role="dialog" aria-modal="true" aria-label={`Quality rules version ${rules.version}`}>
        <div className="drawer-head">
          <div><h2>Version {rules.version} {rules.is_current && <Tag tone="success">In use</Tag>}</h2>
            <p className="muted">{fmtDateTime(rules.start_date)} · {rules.created_by_name} · read-only</p></div>
          <button className="icon-btn" aria-label="Close" onClick={onClose}><X size={18} /></button>
        </div>
        <div className="drawer-body">
          <dl className="details">
            <dt>Minimum AI confidence</dt><dd>{rules.min_confidence}</dd>
            <dt>Alert severity</dt><dd><StatusBadge value={rules.alert_severity} /></dd>
            <dt>Maximum defect rate</dt><dd>{rules.max_defect_rate} defects per 100 m</dd>
            <dt>Length margin</dt><dd>{rules.length_margin_m} m</dd>
            <dt>Borderline range</dt><dd>{rules.borderline_range} points per 100 m</dd>
            <dt>Grade limits</dt><dd>{rules.grade_limits.map((g) => `${g.grade} ≤ ${g.max_points_per_100m}`).join(' · ')}</dd>
          </dl>
          <table className="table compact">
            <thead><tr><th>Defect type</th><th>From (cm)</th><th>To (cm)</th><th>Severity</th><th className="right">Points</th></tr></thead>
            <tbody>{rules.point_rules.map((p, i) => (
              <tr key={i}><td>{p.defect_type_name}</td><td>{p.min_size_cm}</td><td>{p.max_size_cm}</td><td><StatusBadge value={p.severity} /></td><td className="right">{p.points}</td></tr>
            ))}</tbody>
          </table>
        </div>
      </aside>
    </div>
  );
}
