import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { PackagePlus, Printer } from 'lucide-react';
import { ApiError, type RollDetail } from '@texeye/shared';
import { Button, Card, ErrorBanner, Field, PageHeader, StatusBadge, TextInput } from '../../components/ui';
import { api } from '../../lib/api';
import { useToast } from '../../lib/toast';
import { QrLabel } from './QrLabel';

const EMPTY = { article_no: '', lot_no: '', length_m: '', width_cm: '' };
const DEC = /^\d+(\.\d{1,2})?$/;

/** UC-12 Register Fabric Roll. Only the four fields required by the SRDS. */
export function RegisterRoll() {
  const nav = useNavigate();
  const toast = useToast();
  const [f, setF] = useState(EMPTY);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [created, setCreated] = useState<RollDetail | null>(null);
  const set = (k: keyof typeof EMPTY) => (e: { target: { value: string } }) => setF({ ...f, [k]: e.target.value });

  function validate() {
    const e: Record<string, string> = {};
    if (!f.article_no.trim()) e.article_no = 'Enter the article number.';
    if (!f.lot_no.trim()) e.lot_no = 'Enter the lot number.';
    if (!DEC.test(f.length_m.trim()) || Number(f.length_m) <= 0) e.length_m = 'Enter a positive length in metres (up to 2 decimals).';
    if (!DEC.test(f.width_cm.trim()) || Number(f.width_cm) <= 0) e.width_cm = 'Enter a positive width in centimetres (up to 2 decimals).';
    return e;
  }

  async function submit(e: FormEvent) {
    e.preventDefault();
    const errs = validate();
    setErrors(errs); setFormError(null);
    if (Object.keys(errs).length) return;
    setBusy(true);
    try {
      const roll = await api.registerRoll({ article_no: f.article_no.trim(), lot_no: f.lot_no.trim(),
        length_m: f.length_m.trim(), width_cm: f.width_cm.trim() });
      setCreated(roll);
      toast('success', `Roll ${roll.roll_code} registered.`);
    } catch (err) {
      if (err instanceof ApiError) { setErrors(err.fieldErrors()); setFormError(err.message); }
      else setFormError('The roll was not registered. Please try again.');
    } finally { setBusy(false); }
  }

  if (created) {
    return (
      <>
        <PageHeader title="Roll registered" subtitle="Print the QR label and attach it to the roll." />
        <div className="grid-2">
          <Card title="QR label">
            <QrLabel roll={created} />
            <div className="row gap-sm mt">
              <Button variant="primary" icon={Printer} onClick={() => window.open(`/inventory/rolls/${created.roll_code}/label`, '_blank', 'noopener')}>Print label</Button>
            </div>
          </Card>
          <Card title="Roll details">
            <dl className="details">
              <dt>Roll code</dt><dd className="mono">{created.roll_code}</dd>
              <dt>Article number</dt><dd>{created.article_no}</dd>
              <dt>Lot number</dt><dd>{created.lot_no}</dd>
              <dt>Length</dt><dd>{created.length_m} m</dd>
              <dt>Width</dt><dd>{created.width_cm} cm</dd>
              <dt>Status</dt><dd><StatusBadge value={created.status} /></dd>
              <dt>Roll history</dt><dd>{created.history.map((h) => h.type_label).join(', ')} entry recorded</dd>
            </dl>
            <div className="row gap-sm mt">
              <Button variant="secondary" icon={PackagePlus} onClick={() => { setCreated(null); setF(EMPTY); }}>Register another roll</Button>
              <Link className="btn btn-ghost" to={`/inventory/rolls/${created.roll_code}`}>Open roll</Link>
            </div>
          </Card>
        </div>
      </>
    );
  }

  return (
    <>
      <PageHeader title="Register Fabric Roll" subtitle="A unique roll code and QR label are created when you save." />
      <Card className="narrow">
        <form onSubmit={submit} noValidate className="form-grid">
          {formError && <ErrorBanner message={formError} />}
          <div className="grid-2 tight">
            <Field label="Article number" htmlFor="article_no" error={errors.article_no} required>
              <TextInput id="article_no" value={f.article_no} onChange={set('article_no')} invalid={!!errors.article_no} maxLength={50} autoFocus />
            </Field>
            <Field label="Lot number" htmlFor="lot_no" error={errors.lot_no} required>
              <TextInput id="lot_no" value={f.lot_no} onChange={set('lot_no')} invalid={!!errors.lot_no} maxLength={50} />
            </Field>
            <Field label="Registered length (m)" htmlFor="length_m" error={errors.length_m} required>
              <TextInput id="length_m" inputMode="decimal" value={f.length_m} onChange={set('length_m')} invalid={!!errors.length_m} placeholder="e.g. 120.50" />
            </Field>
            <Field label="Fabric width (cm)" htmlFor="width_cm" error={errors.width_cm} required>
              <TextInput id="width_cm" inputMode="decimal" value={f.width_cm} onChange={set('width_cm')} invalid={!!errors.width_cm} placeholder="e.g. 160" />
            </Field>
          </div>
          <div className="row gap-sm justify-end">
            <Button variant="ghost" type="button" onClick={() => nav(-1)}>Cancel</Button>
            <Button variant="primary" type="submit" icon={PackagePlus} loading={busy}>Register roll</Button>
          </div>
        </form>
      </Card>
    </>
  );
}
