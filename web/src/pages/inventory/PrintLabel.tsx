import { useEffect } from 'react';
import { useParams } from 'react-router-dom';
import { Printer } from 'lucide-react';
import { Button, ErrorBanner, Loading } from '../../components/ui';
import { api } from '../../lib/api';
import { useLoad } from '../../lib/useLoad';
import { QrLabel } from './QrLabel';

/** Print-only page: one label, black on white, sized for a 100 × 60 mm label. */
export function PrintLabel() {
  const { code = '' } = useParams();
  const { data, error, loading } = useLoad(() => api.roll(code), [code]);
  useEffect(() => { document.title = `Label ${code}`; }, [code]);
  return (
    <div className="print-page">
      <div className="no-print print-bar">
        <span>Label preview — use a 100 × 60 mm label or A4 paper.</span>
        <Button variant="primary" icon={Printer} onClick={() => window.print()} disabled={!data}>Print</Button>
      </div>
      {loading && <Loading />}
      {error && <ErrorBanner message={error} />}
      {data && <QrLabel roll={data} print />}
    </div>
  );
}
