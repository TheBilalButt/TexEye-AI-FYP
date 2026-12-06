import { useEffect, useState } from 'react';
import { View } from 'react-native';
import { useNavigation, useRoute } from '@react-navigation/native';
import { Check, Home, X } from 'lucide-react-native';
import { ApiError, label, type Inspection, type ScanCheck } from '@texeye/shared';
import { Banner, Button, Card, Divider, Row, StatusChip, Txt } from '../components/ui';
import { Screen } from '../components/Screen';
import { api } from '../api';
import { PreparedCard } from './HomeScreen';
import { useStation } from '../station';
import { useTheme } from '../theme';

/**
 * UC-01 steps 4–7: show the scanned roll; the operator confirms that it is the roll on the
 * machine, and the back-end prepares a Ready inspection. "Not this roll" creates nothing (5a).
 */
export function RollDetailsScreen() {
  const t = useTheme();
  const nav = useNavigation<any>();
  const route = useRoute<any>();
  const st = useStation();
  const result: ScanCheck = route.params.result;
  const [prepared, setPrepared] = useState<Inspection | null>(result.already_prepared);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const r = result.roll;
  const [cancelled, setCancelled] = useState(false);
  useEffect(() => { if (result.already_prepared) st.setCurrent(result.already_prepared); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  async function confirm() {
    setBusy(true); setError(null);
    try {
      const insp = await api.prepareInspection(r.roll_code, result.machine.machine_id);
      setPrepared(insp); st.setCurrent(insp);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'The inspection was not prepared. Please try again.');
    } finally { setBusy(false); }
  }

  const footer = cancelled ? (
    <Button title="Back to Home" icon={Home} onPress={() => nav.navigate('Tabs', { screen: 'Home' })} />
  ) : prepared ? (
    <Button title="Back to Home" icon={Home} variant="secondary" onPress={() => nav.navigate('Tabs', { screen: 'Home' })} />
  ) : result.can_prepare ? (
    <>
      <Button title="Confirm roll" icon={Check} onPress={confirm} loading={busy} accessibilityHint="Prepares an inspection with status Ready" />
      <Button title="Not this roll" icon={X} variant="secondary" onPress={() => nav.goBack()} disabled={busy} />
    </>
  ) : (
    <Button title="Scan another roll" variant="secondary" onPress={() => nav.goBack()} />
  );

  return (
    <Screen footer={footer}>
      {cancelled ? (
        <Banner tone="info">The inspection was cancelled and kept as a record. The roll keeps its status and the machine is free.</Banner>
      ) : prepared ? (
        <Banner tone="success"><Txt kind="body"><Txt kind="body" style={{ fontFamily: t.font.semibold }}>Inspection ready. </Txt>
          {result.already_prepared ? 'This roll was already prepared on this machine.' : 'The inspection was created with status Ready. The roll keeps its status.'}</Txt></Banner>
      ) : !result.can_prepare ? (
        <Banner tone="critical">
          <Txt kind="body" style={{ fontFamily: t.font.semibold, marginBottom: 4 }}>This roll cannot be prepared</Txt>
          {result.blockers.map((b) => <Txt key={b.code} kind="body">• {b.message}</Txt>)}
        </Banner>
      ) : (
        <Txt kind="body">Check that these details match the roll loaded on {result.machine.name}.</Txt>
      )}
      {error && <Banner tone="critical">{error}</Banner>}

      <Card>
        <Txt kind="label">Roll</Txt>
        <Txt kind="mono" style={{ fontSize: 22, marginTop: 6, marginBottom: 4 }}>{r.roll_code}</Txt>
        <StatusChip value={r.status} />
        <Divider />
        <Row k="Article number" v={r.article_no} />
        <Row k="Lot number" v={r.lot_no} />
        <Row k="Registered length" v={`${Number(r.length_m).toLocaleString()} m`} />
        <Row k="Fabric width" v={`${Number(r.width_cm).toLocaleString()} cm`} />
        <Row k="Latest quality result" v={r.result ? <StatusChip value={r.result} /> : 'None yet'} />
        <Row k="Machine" v={result.machine.name} />
      </Card>

      {prepared && !cancelled && <PreparedOrSummary inspection={prepared} onCancelled={() => setCancelled(true)} />}
      <View style={{ height: 4 }} />
      <Txt kind="small">Statuses: lifecycle “{label(r.status)}” is separate from the quality result.</Txt>
    </Screen>
  );
}

function PreparedOrSummary({ inspection, onCancelled }: { inspection: Inspection; onCancelled: () => void }) {
  const st = useStation();
  // Show the live card (with Cancel) when it is the station's current inspection.
  if (st.current?.inspection_id === inspection.inspection_id) return <PreparedCard onCancelled={onCancelled} />;
  return <Card><Row k="Inspection" v={<StatusChip value={inspection.status} />} /></Card>;
}
