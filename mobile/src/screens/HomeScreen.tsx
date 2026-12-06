import { useCallback, useState } from 'react';
import { Modal, Pressable, RefreshControl, ScrollView, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useFocusEffect, useNavigation } from '@react-navigation/native';
import { Camera, Check, ChevronRight, Cog, Factory, Play, ScanLine, UserRound, X } from 'lucide-react-native';
import { ApiError } from '@texeye/shared';
import { Banner, Button, Card, Divider, StatusChip, Txt } from '../components/ui';
import { useAuth } from '../auth';
import { api } from '../api';
import { useStation } from '../station';
import { useTheme } from '../theme';

/** Floor Operator dashboard: operator, inspection station, honest device state, Scan Roll QR Code. */
export function HomeScreen() {
  const t = useTheme();
  const nav = useNavigation<any>();
  const { me } = useAuth();
  const st = useStation();
  const [picker, setPicker] = useState(false);
  useFocusEffect(useCallback(() => { st.refresh(); }, [])); // eslint-disable-line react-hooks/exhaustive-deps

  return (
    <SafeAreaView style={{ flex: 1, backgroundColor: t.c.background }} edges={['top', 'left', 'right']}>
      <ScrollView contentContainerStyle={{ padding: 20, gap: 16 }}
        refreshControl={<RefreshControl refreshing={st.loading} onRefresh={st.refresh} tintColor={t.c.primary} colors={[t.c.primary]} />}>
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
          <Txt kind="title">TexEye AI</Txt>
          <Pressable onPress={() => nav.navigate('Account')} accessibilityRole="button" accessibilityLabel="Account"
            style={{ width: 48, height: 48, alignItems: 'center', justifyContent: 'center' }}>
            <UserRound size={24} color={t.c.text} />
          </Pressable>
        </View>

        <Card style={{ flexDirection: 'row', alignItems: 'center', gap: 14 }}>
          <View style={{ width: 48, height: 48, borderRadius: 24, backgroundColor: t.c.surfaceRaised, alignItems: 'center', justifyContent: 'center' }}>
            <Txt kind="h2">{me?.name.split(' ').map((p) => p[0]).slice(0, 2).join('').toUpperCase()}</Txt>
          </View>
          <View style={{ flex: 1 }}>
            <Txt kind="h2">{me?.name}</Txt>
            <Txt kind="small">{me?.role_name}</Txt>
          </View>
        </Card>

        {st.error && <Banner tone="critical">{st.error}</Banner>}

        <Card>
          <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
            <Txt kind="label">Inspection station</Txt>
            {st.current ? <StatusChip value={st.current.status} text={`${st.current.status_label} inspection`} />
              : st.machine ? <StatusChip value="Incomplete" text="No active inspection" /> : null}
          </View>
          <Pressable onPress={() => setPicker(true)} accessibilityRole="button" accessibilityLabel="Choose inspection machine"
            style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 56, marginTop: 8 }}>
            <Factory size={22} color={t.c.primary} />
            <View style={{ flex: 1 }}>
              <Txt kind="h2">{st.machine?.name ?? 'Choose your machine'}</Txt>
              <Txt kind="small">{st.machine ? 'Tap to change machine' : 'Required before scanning a roll'}</Txt>
            </View>
            <ChevronRight size={20} color={t.c.textSecondary} />
          </Pressable>
          <Divider />
          <Device icon={Camera} name="Camera" state={st.machine?.devices.camera.label ?? 'Not connected'} />
          <Device icon={Cog} name="Encoder" state={st.machine?.devices.encoder.label ?? 'Not connected'} />
          <Txt kind="small" style={{ marginTop: 6 }}>Camera and encoder integration is planned for the next development phase.</Txt>
        </Card>

        {st.current ? <PreparedCard /> : (
          <Button title="Scan Roll QR Code" icon={ScanLine} disabled={!st.machine} onPress={() => nav.navigate('Scan')}
            accessibilityHint="Opens the camera to read the roll's QR label" />
        )}
      </ScrollView>
      <MachinePicker open={picker} onClose={() => setPicker(false)} />
    </SafeAreaView>
  );
}

function Device({ icon: Icon, name, state }: { icon: typeof Camera; name: string; state: string }) {
  const t = useTheme();
  const s = t.status('neutral');
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 44 }}>
      <Icon size={20} color={t.c.textSecondary} />
      <Txt kind="body" style={{ flex: 1 }}>{name}</Txt>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
        <X size={14} color={s.fg} />
        <Txt kind="small" color={s.fg}>{state}</Txt>
      </View>
    </View>
  );
}

/** The prepared (Ready) inspection: Start stays unavailable; the operator may cancel it (UC-02 1b). */
export function PreparedCard({ onCancelled }: { onCancelled?: () => void }) {
  const t = useTheme();
  const { me } = useAuth();
  const st = useStation();
  const [confirm, setConfirm] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const i = st.current;
  if (!i) return null;
  const mine = i.operator_id === me?.user_id;

  async function cancel() {
    setBusy(true); setError(null);
    try { await api.cancelInspection(i!.inspection_id); setConfirm(false); st.setCurrent(null); onCancelled?.(); await st.refresh(); }
    catch (e) { setConfirm(false); setError(e instanceof ApiError ? e.message : 'The inspection was not cancelled.'); }
    finally { setBusy(false); }
  }

  return (
    <Card style={{ borderColor: t.status('brand').border }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <Txt kind="label">Prepared inspection</Txt>
        <StatusChip value={i.status} />
      </View>
      <Txt kind="mono" style={{ marginTop: 10 }}>{i.roll_code}</Txt>
      <Txt kind="small">Roll status: {i.roll_status_label} · prepared by {mine ? 'you' : i.operator_name}</Txt>
      {error && <View style={{ marginTop: 12 }}><Banner tone="critical">{error}</Banner></View>}
      <View style={{ gap: 10, marginTop: 16 }}>
        <Button title="Start Inspection" icon={Play} disabled onPress={() => {}} accessibilityHint={i.start_unavailable_reason} />
        <Txt kind="small">{i.start_unavailable_reason}</Txt>
        {mine && i.can_cancel && <Button title="Cancel Inspection" variant="danger" icon={X} onPress={() => setConfirm(true)} />}
      </View>
      <Modal visible={confirm} transparent animationType="fade" onRequestClose={() => setConfirm(false)}>
        <View style={{ flex: 1, backgroundColor: t.c.overlay, justifyContent: 'center', padding: 20 }}>
          <Card style={{ padding: 20, gap: 12 }}>
            <Txt kind="h2">Cancel this inspection?</Txt>
            <Txt kind="body">The inspection record is kept as Cancelled. Roll {i.roll_code} keeps its status and the machine becomes free.</Txt>
            <View style={{ flexDirection: 'row', gap: 10, marginTop: 8 }}>
              <Button title="Keep" variant="secondary" style={{ flex: 1 }} onPress={() => setConfirm(false)} />
              <Button title="Cancel it" variant="danger" style={{ flex: 1 }} loading={busy} onPress={cancel} />
            </View>
          </Card>
        </View>
      </Modal>
    </Card>
  );
}

function MachinePicker({ open, onClose }: { open: boolean; onClose: () => void }) {
  const t = useTheme();
  const st = useStation();
  return (
    <Modal visible={open} transparent animationType="slide" onRequestClose={onClose}>
      <View style={{ flex: 1, backgroundColor: t.c.overlay, justifyContent: 'flex-end' }}>
        <View style={{ backgroundColor: t.c.surface, borderTopLeftRadius: 16, borderTopRightRadius: 16, padding: 20, gap: 8 }}>
          <Txt kind="h2" style={{ marginBottom: 8 }}>Inspection machine</Txt>
          {st.machines.length === 0 && <Txt kind="small">No machines are registered. Ask the Administrator.</Txt>}
          {st.machines.map((m) => {
            const sel = m.machine_id === st.machine?.machine_id;
            return (
              <Pressable key={m.machine_id} onPress={async () => { await st.choose(m.machine_id); onClose(); }}
                accessibilityRole="radio" accessibilityState={{ selected: sel }}
                style={{ flexDirection: 'row', alignItems: 'center', gap: 12, minHeight: 56, paddingHorizontal: 12, borderRadius: 10, borderWidth: 1,
                  borderColor: sel ? t.c.primary : t.c.border, backgroundColor: sel ? t.status('brand').bg : 'transparent' }}>
                <Factory size={20} color={sel ? t.c.primary : t.c.textSecondary} />
                <View style={{ flex: 1 }}>
                  <Txt kind="body">{m.name}</Txt>
                  <Txt kind="small">{m.active_inspection ? `${m.active_inspection.status} inspection · ${m.active_inspection.roll_code}` : 'No active inspection'}</Txt>
                </View>
                {sel && <Check size={20} color={t.c.primary} />}
              </Pressable>
            );
          })}
          <Button title="Close" variant="ghost" onPress={onClose} />
        </View>
      </View>
    </Modal>
  );
}
